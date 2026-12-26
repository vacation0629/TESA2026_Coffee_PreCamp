"""Build bid options from a normalized snapshot without a dashboard or a market connection."""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Any

from dashboard.field_catalog import count, number
from dashboard.matching import Allocation, Match, allocate_sacks, filter_matches, maximize_allocation_value

Record = dict[str, Any]
Matcher = Callable[[list[Record], list[Record]], list[Match]]


@dataclass(frozen=True)
class ObservedPrice:
    thb_per_kg: float
    round_number: int
    source: str
    buyer_id: str | None = None
    lot_id: str | None = None
    lot_grade: str | None = None


@dataclass(frozen=True)
class PlanningSnapshot:
    lots: list[Record]
    buyers: list[Record]
    round_number: int
    round_cap: int | None = None
    prices: tuple[ObservedPrice, ...] = ()


@dataclass(frozen=True)
class Candidate:
    match: Match
    price: ObservedPrice | None
    kg_per_sack: float | None

    @property
    def key(self) -> tuple[str, str]:
        return self.match.buyer_id, self.match.lot_id

    @property
    def spread_per_kg(self) -> Decimal | None:
        if self.price is None or self.match.value is None:
            return None
        return Decimal(str(self.price.thb_per_kg)) - Decimal(str(self.match.value))

    @property
    def offer_per_sack(self) -> Decimal | None:
        if self.price is None or self.kg_per_sack is None:
            return None
        return Decimal(str(self.price.thb_per_kg)) * Decimal(str(self.kg_per_sack))

    @property
    def spread_per_sack(self) -> Decimal | None:
        spread = self.spread_per_kg
        return spread * Decimal(str(self.kg_per_sack)) if spread is not None and self.kg_per_sack is not None else None


@dataclass(frozen=True)
class PlannedBid:
    candidate: Candidate
    sacks: int

    def draft_row(self) -> Record:
        buyer_id, lot_id = self.candidate.key
        quote = self.candidate.price
        return {"buyer_id": buyer_id, "lot_id": lot_id, "sacks": self.sacks,
                "price_per_kg": quote.thb_per_kg if quote is not None else None}


@dataclass(frozen=True)
class BidPlan:
    goals: tuple[str, ...]
    bids: tuple[PlannedBid, ...]

    @property
    def sacks(self) -> int:
        return sum(bid.sacks for bid in self.bids)

    @property
    def buyers_served(self) -> int:
        return len({bid.candidate.match.buyer_id for bid in self.bids})

    @property
    def offer_total(self) -> Decimal | None:
        return _bid_total(self.bids, lambda candidate: candidate.offer_per_sack)

    @property
    def spread_total(self) -> Decimal | None:
        return _bid_total(self.bids, lambda candidate: candidate.spread_per_sack)


def _bid_total(
    bids: tuple[PlannedBid, ...], value: Callable[[Candidate], Decimal | None],
) -> Decimal | None:
    total = Decimal(0)
    for bid in bids:
        unit_value = value(bid.candidate)
        if unit_value is None:
            return None
        total += unit_value * bid.sacks
    return total


@dataclass(frozen=True)
class PlanOptions:
    matches: list[Match]
    candidates: dict[tuple[str, str], Candidate]
    plans: tuple[BidPlan, ...]
    notices: tuple[str, ...]
    demand: int


def latest_price(
    prices: Sequence[ObservedPrice], round_number: int, lot: Record, buyer_id: str,
) -> ObservedPrice | None:
    """Prefer the most recent compatible price, then the most specific scope."""
    compatible = [
        (price.round_number, sum(scope is not None for scope in (price.buyer_id, price.lot_id, price.lot_grade)), i, price)
        for i, price in enumerate(prices)
        if price.round_number <= round_number
        and (price.buyer_id is None or price.buyer_id == buyer_id)
        and (price.lot_id is None or price.lot_id == lot["lot_id"])
        and (price.lot_grade is None or price.lot_grade == lot.get("lot_grade"))
        and (number(price.thb_per_kg) or 0) > 0
    ]
    return max(compatible)[-1] if compatible else None


Goal = Callable[[list[Candidate], list[Record], int], tuple[list[Allocation], str | None]]


def most_sacks(candidates: list[Candidate], buyers: list[Record], cap: int) -> tuple[list[Allocation], str | None]:
    return allocate_sacks([item.match for item in candidates], buyers, cap), None


def highest_offer_total(
    candidates: list[Candidate], buyers: list[Record], cap: int,
) -> tuple[list[Allocation], str | None]:
    scores = {item.key: value for item in candidates if (value := item.offer_per_sack) is not None}
    allocations = maximize_allocation_value([item.match for item in candidates], buyers, cap, scores)
    if not scores:
        return [], "Highest offer total needs an observed price and sack weight on an eligible lot."
    if len(scores) < len(candidates):
        return allocations, "Highest offer total compares the eligible lots with both price and weight recorded."
    return allocations, None


def best_spread(candidates: list[Candidate], buyers: list[Record], cap: int) -> tuple[list[Allocation], str | None]:
    positive = [(item, gap) for item in candidates if (gap := item.spread_per_kg) is not None and gap > 0]
    if not positive:
        return [], "Best spread needs a recorded price above its lot reference value."
    scores = {item.key: value for item, _ in positive if (value := item.spread_per_sack) is not None}
    if len(scores) == len(positive):
        return maximize_allocation_value([item.match for item, _ in positive], buyers, cap, scores), None
    peak = max(gap for _, gap in positive)
    allocations = allocate_sacks([item.match for item, gap in positive if gap == peak], buyers, cap)
    return allocations, "Best spread compares THB/kg when sack weights are unavailable."


DEFAULT_GOALS: tuple[tuple[str, Goal], ...] = (
    ("Most sacks", most_sacks),
    ("Highest offer total", highest_offer_total),
    ("Best spread", best_spread),
)


def _valid_allocations(
    rows: list[Allocation], eligible_pairs: set[tuple[str, str]], cap: int,
    stock: dict[str, int], demand: dict[str, int],
) -> bool:
    by_lot: Counter[str] = Counter()
    by_buyer: Counter[str] = Counter()
    seen = set()
    for row in rows:
        key = row.match.buyer_id, row.match.lot_id
        sacks = count(row.sacks)
        if key not in eligible_pairs or key in seen or not sacks or sacks != row.sacks:
            return False
        seen.add(key)
        by_buyer[key[0]] += sacks
        by_lot[key[1]] += sacks
    return (
        sum(by_lot.values()) <= cap
        and all(quantity <= stock[lot_id] for lot_id, quantity in by_lot.items())
        and all(quantity <= demand[buyer_id] for buyer_id, quantity in by_buyer.items())
    )


def build_bid_plans(
    snapshot: PlanningSnapshot, matcher: Matcher = filter_matches,
    goals: Sequence[tuple[str, Goal]] = DEFAULT_GOALS,
) -> PlanOptions:
    matches = matcher(snapshot.lots, snapshot.buyers)
    lots = {lot["lot_id"]: lot for lot in snapshot.lots}
    buyer_demand = {buyer["buyer_id"]: count(buyer.get("demand_sacks")) or 0 for buyer in snapshot.buyers}
    lot_stock = {lot_id: count(lot.get("remaining_sacks")) or 0 for lot_id, lot in lots.items()}
    candidates = {}
    for match in matches:
        if match.eligible and match.buyer_id in buyer_demand and lot_stock.get(match.lot_id, 0) > 0:
            lot = lots[match.lot_id]
            weight = number(lot.get("sack_weight_kg"))
            quote = latest_price(snapshot.prices, snapshot.round_number, lot, match.buyer_id)
            candidates[match.buyer_id, match.lot_id] = Candidate(match, quote, weight if weight and weight > 0 else None)
    demand = sum(buyer_demand.values())
    stock = sum(lot_stock.values())
    cap = min(demand, stock, snapshot.round_cap if snapshot.round_cap is not None else stock)
    active = [item for item in candidates.values() if buyer_demand[item.match.buyer_id] > 0]
    active_keys = {item.key for item in active}
    plans: dict[tuple, BidPlan] = {}
    notices = []
    if active and cap > 0:
        for label, goal in goals:
            allocation, notice = goal(active, snapshot.buyers, cap)
            if notice:
                notices.append(notice)
            if allocation:
                if not _valid_allocations(allocation, active_keys, cap, lot_stock, buyer_demand):
                    notices.append(f"{label} returned an allocation outside the eligible stock, demand, or round cap.")
                    continue
                key = tuple(sorted((row.match.buyer_id, row.match.lot_id, row.sacks) for row in allocation))
                if key in plans:
                    prior = plans[key]
                    plans[key] = replace(prior, goals=(*prior.goals, label))
                else:
                    bids = tuple(
                        PlannedBid(candidates[row.match.buyer_id, row.match.lot_id], row.sacks) for row in allocation
                    )
                    plans[key] = BidPlan((label,), bids)
    return PlanOptions(matches, candidates, tuple(plans.values()), tuple(notices), demand)
