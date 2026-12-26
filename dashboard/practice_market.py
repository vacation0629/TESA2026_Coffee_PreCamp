from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any

from dashboard import v3_config
from dashboard.field_catalog import BUYER_GROUPS, LOT_GROUPS, count, number, read_record
from dashboard.planning import ObservedPrice, PlanningSnapshot


def practice_price_index(round_number: int) -> float:
    return v3_config.PRACTICE_PRICE_INDEX[round_number - 1]


@dataclass(frozen=True)
class PracticeBid:
    buyer_id: str
    lot_id: str
    sacks: int
    price_per_kg: float


@dataclass(frozen=True)
class PracticeFill:
    bid: PracticeBid
    sacks_sold: int
    reference_value: float | None
    outcome: str


class PracticeMarket:
    """A practice inventory with explicit submission and fill-recording stages."""

    def __init__(self) -> None:
        self.round_number = 1
        self.round_count = len(v3_config.PRACTICE_PRICE_INDEX)
        self.round_cap = v3_config.PRACTICE_ROUND_CAP
        self.lot_profiles, self.buyer_profiles = v3_config.load_practice_profiles()
        self.stock = {lot_id: lot["initial_sacks"] for lot_id, lot in self.lot_profiles.items()}
        self.history: dict[int, list[PracticeFill]] = {}
        self.pending: tuple[PracticeBid, ...] = ()

    @property
    def settled(self) -> bool:
        return self.round_number in self.history

    @property
    def complete(self) -> bool:
        return self.settled and self.round_number == self.round_count

    def board(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        lots = [
            read_record({
                "sack_weight_kg": v3_config.PRACTICE_SACK_WEIGHT_KG, **lot,
                "remaining_sacks": self.stock[lot_id],
            }, LOT_GROUPS)
            for lot_id, lot in self.lot_profiles.items()
        ]
        buyers = [read_record(buyer, BUYER_GROUPS) for buyer in self.buyer_profiles]
        for buyer in buyers:
            if buyer["demand_sacks"] is not None:
                buyer["demand_sacks"] = max(0, buyer["demand_sacks"] - self.round_number + 1)
        return lots, buyers

    def snapshot(self) -> PlanningSnapshot:
        lots, buyers = self.board()
        prices = tuple(
            ObservedPrice(round(price * practice_price_index(self.round_number), 2), self.round_number,
                          f"Demo price history · R{self.round_number}", buyer_id=buyer_id)
            for buyer_id, price in v3_config.PRACTICE_START_PRICES.items()
        )
        return PlanningSnapshot(lots, buyers, self.round_number, self.round_cap, prices)

    def submit(self, rows: list[dict[str, Any]]) -> None:
        if self.settled or self.pending:
            raise ValueError("This round already has a submission or a recorded outcome.")
        if not rows:
            raise ValueError("Add a bid or pass the round.")
        lots, buyers = self.board()
        matches = {(m.buyer_id, m.lot_id): m for m in v3_config.match_lots(lots, buyers)}
        offers = []
        requested = Counter()
        for index, row in enumerate(rows, start=1):
            buyer_id, lot_id = row.get("buyer_id"), row.get("lot_id")
            if not isinstance(buyer_id, str) or not isinstance(lot_id, str):
                raise ValueError(f"Bid {index} needs a buyer and a lot.")
            match = matches.get((buyer_id, lot_id))
            if match is None or not match.eligible:
                raise ValueError(f"Bid {index} needs an in-stock lot that meets the buyer requirements.")
            sacks, price = count(row.get("sacks")), number(row.get("price_per_kg"))
            if not sacks or price is None or round(price, 2) <= 0:
                raise ValueError(f"Bid {index} needs whole sacks and a positive price in THB/kg.")
            requested[lot_id] += sacks
            if requested[lot_id] > self.stock[lot_id]:
                raise ValueError(f"{lot_id} has {self.stock[lot_id]} sacks available.")
            offers.append(PracticeBid(buyer_id, lot_id, sacks, round(price, 2)))
        if sum(requested.values()) > self.round_cap:
            raise ValueError(f"Offer up to {self.round_cap} sacks per practice round.")

        self.pending = tuple(offers)

    def suggested_fills(self) -> list[int]:
        """Prefill a practice result from demand and bid size alone."""
        _, buyers = self.board()
        demand = {buyer["buyer_id"]: buyer["demand_sacks"] or 0 for buyer in buyers}
        quantities = []
        for bid in self.pending:
            sold = min(bid.sacks, demand[bid.buyer_id])
            demand[bid.buyer_id] -= sold
            quantities.append(sold)
        return quantities

    def record_fills(self, quantities: list[int]) -> None:
        if not self.pending or self.settled or len(quantities) != len(self.pending):
            raise ValueError("Enter a filled quantity for every pending bid.")
        lots, buyers = self.board()
        demand = {buyer["buyer_id"]: buyer["demand_sacks"] or 0 for buyer in buyers}
        references = {lot["lot_id"]: lot["lot_evaluated_value"] for lot in lots}
        available = self.stock.copy()
        fills = []
        for bid, quantity in zip(self.pending, quantities):
            sold = count(quantity)
            if sold is None or sold > bid.sacks:
                raise ValueError("A fill must be a whole sack count within the submitted quantity.")
            if sold > demand[bid.buyer_id] or sold > available[bid.lot_id]:
                raise ValueError(f"Recorded fills exceed the demand or stock for {bid.buyer_id} and {bid.lot_id}.")
            demand[bid.buyer_id] -= sold
            available[bid.lot_id] -= sold
            outcome = "Unfilled" if sold == 0 else "Partial fill" if sold < bid.sacks else "Filled"
            fills.append(PracticeFill(bid, sold, references[bid.lot_id], outcome))
        self.stock = available
        self.history[self.round_number] = fills
        self.pending = ()

    def pass_round(self) -> None:
        if self.pending or self.settled:
            raise ValueError("Only a round without a submission or recorded outcome can be passed.")
        self.history[self.round_number] = []

    def advance(self) -> None:
        if not self.settled or self.complete:
            raise ValueError("A settled practice round is required to advance.")
        self.round_number += 1
