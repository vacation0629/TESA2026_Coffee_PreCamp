"""Replay observed RFQs against modeled competition. Uses only local files."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
import math
from pathlib import Path
import random
from statistics import mean


HERE = Path(__file__).resolve().parent
KG_PER_SACK = 60
UNSOLD_PAYOUT = 0.80
BUYER_CEILING = {"3": 1.12, "4": 1.09, "5": 1.00, "6": 1.02}
REGIMES = {"crowded": -0.035, "base": 0.0, "loose": 0.035}


@dataclass(frozen=True)
class Profile:
    name: str
    instant: float
    commercial: float
    pace: float
    finish_discount: float = 0
    adaptive: bool = False


PROFILES = [
    Profile("Clear early", .89, .93, 6),
    Profile("Near value", .98, 1.00, 1.7),
    Profile("Premium then clear", 1.04, 1.09, 2, .14),
    Profile("Step down", .99, 1.04, 2.4, .09),
    Profile("Buyer adaptive", .96, 1.01, 2.2, .045, True),
    Profile("Adaptive volume", .93, .98, 4, .035, True),
]


def model_competition(rounds, truth, rng, shift):
    """Build shared per-RFQ scenarios from observed rival fill volumes."""
    competition = {}
    for round_data in rounds:
        market = round_data["market"]
        own_fills = round_data.get("team_fills", {})
        lower, upper = defaultdict(lambda: 0.0), defaultdict(lambda: math.inf)
        for result in round_data["team_results"]:
            rfq, lot, _, filled, ask, reason = result.split(" ", 5)
            ratio = float(ask) / truth[int(lot.rsplit("-", 1)[1])]
            if int(filled):
                lower[rfq] = max(lower[rfq], ratio)
            if reason == "แพงเกินเพดานผู้ซื้อ":
                upper[rfq] = min(upper[rfq], ratio - .0001)
        for request, recorded in zip(round_data["requests"], market, strict=True):
            rfq, buyer, kind, demand, _ = request
            if recorded[:3] != [buyer, kind, demand]:
                raise ValueError(f"RFQ and settlement disagree for {rfq}")
            ceiling = BUYER_CEILING[buyer] + shift + rng.uniform(-.045, .045)
            if lower[rfq] <= upper[rfq]:
                ceiling = min(upper[rfq], max(lower[rfq], ceiling))
            rival_qty = max(0, min(demand, recorded[3] - own_fills.get(rfq, 0)))
            center = (.965 if kind == "Instant" else .985) + shift
            bids = [min(ceiling, rng.gauss(center, .062)) for _ in range(rival_qty)]
            competition[rfq] = ceiling, bids
    return competition


def round_offers(profile, round_number, requests, lots, stock, adjustments):
    left = 7 - round_number
    allocated = defaultdict(int)
    offers = defaultdict(list)
    progress = (round_number - 1) / 5
    # Lots with fewer matches have fewer ways to spend the available demand.
    lot_order = sorted(lots, key=lambda lot: sum(lot in x[4] for x in requests))
    for lot in lot_order:
        remaining = stock[lot] if left == 1 else min(stock[lot], math.ceil(stock[lot] * profile.pace / left))
        candidates = sorted(
            (x for x in requests if lot in x[4]),
            key=lambda x: (x[2] != "Commercial", -x[3], x[0]),
        )
        for rfq, buyer, kind, demand, _ in candidates:
            quantity = min(remaining, demand - allocated[rfq], 3)
            if quantity <= 0:
                continue
            ratio = profile.commercial if kind == "Commercial" else profile.instant
            ratio -= profile.finish_discount * progress
            ratio += adjustments[lot, buyer] if profile.adaptive else 0
            price = round(lots[lot]["estimate"] * max(.84, ratio), 2)
            offers[rfq].append((lot, quantity, price))
            allocated[rfq] += quantity
            remaining -= quantity
    return offers


def simulate(profile, lots, rounds, truth, competition):
    stock = {lot: data["sacks"] for lot, data in lots.items()}
    adjustments = defaultdict(float)
    revenue = 0.0
    round_counts = []
    for round_data in rounds:
        requests = round_data["requests"]
        offers = round_offers(profile, round_data["round"], requests, lots, stock, adjustments)
        offered = sum(quantity for rows in offers.values() for _, quantity, _ in rows)
        sold = 0
        for rfq, buyer, _, demand, _ in requests:
            ceiling, rivals = competition[rfq]
            # A rival bid carries no lot and wins ties with our simulated bid.
            bids = [(ratio, 0, 1, 0.0) for ratio in rivals]
            for lot, quantity, price in offers[rfq]:
                bids.append((price / truth[lot], lot, quantity, price))
            for ratio, lot, quantity, price in sorted(bids):
                fill = min(demand, quantity) if ratio <= ceiling else 0
                demand -= fill
                if not lot:
                    continue
                stock[lot] -= fill
                sold += fill
                revenue += fill * price * KG_PER_SACK
                change = .018 if fill == quantity else -.04 if ratio > ceiling else -.022
                key = lot, buyer
                adjustments[key] = min(.08, max(-.13, adjustments[key] + change))
        round_counts.append((offered, sold, revenue))
    remaining = sum(stock.values())
    unsold = sum(stock[lot] * truth[lot] * KG_PER_SACK * UNSOLD_PAYOUT for lot in stock)
    intrinsic = sum(lots[lot]["sacks"] * price * KG_PER_SACK for lot, price in truth.items())
    return (revenue + unsold) / intrinsic, sum(row["sacks"] for row in lots.values()) - remaining, revenue + unsold, round_counts


def compare(data, seeds):
    rounds = [row for row in data["rounds"] if "market" in row]
    if not rounds:
        raise ValueError("The replay needs at least one settled round")
    lots = {lot["lot"]: lot for lot in data["lots"]}
    results = {profile.name: defaultdict(list) for profile in PROFILES}
    for seed in range(seeds):
        for regime, shift in REGIMES.items():
            rng = random.Random(160001 + seed)
            truth = {lot: row["estimate"] * rng.uniform(.98, 1.02) for lot, row in lots.items()}
            competition = model_competition(rounds, truth, rng, shift)
            for profile in PROFILES:
                result = simulate(profile, lots, rounds, truth, competition)
                results[profile.name][regime].append(result)
    return rounds, results


def buyer_prices(rounds, names):
    market_by_buyer = defaultdict(list)
    filled_asks = defaultdict(lambda: defaultdict(set))
    ceiling_rejects = defaultdict(lambda: defaultdict(set))
    for round_data in rounds:
        market_buyers = {request[0]: request[1] for request in round_data["requests"]}
        for row in round_data["market"]:
            market_by_buyer[row[0]].append(row)
        for result in round_data["team_results"]:
            rfq, lot, _, filled, ask, reason = result.split(" ", 5)
            buyer = market_buyers[rfq]
            lot = lot.rsplit("-", 1)[1]
            if int(filled):
                filled_asks[buyer][lot].add(float(ask))
            if reason == "แพงเกินเพดานผู้ซื้อ":
                ceiling_rejects[buyer][lot].add(float(ask))

    def price_range(prices):
        low, high = min(prices), max(prices)
        return f"{low:.2f}" if low == high else f"{low:.2f}–{high:.2f}"

    def lot_prices(asks):
        return ", ".join(f"Lot {lot} {price_range(prices)}" for lot, prices in sorted(asks.items())) or "—"

    lines = [
        "",
        "## Named buyers and observed prices",
        "",
        "All price columns use THB/kg. Each buyer can post multiple RFQs with different outcomes. Market ranges pool lots with different quality. The T42 columns show actual paid asks and explicit ceiling rejects by lot.",
        "",
        "| Buyer | Type | Requested | Bought | Fill rate | Market paid range | T42 asks that filled | T42 asks above ceiling |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for buyer, rows in sorted(market_by_buyer.items()):
        requested = sum(row[2] for row in rows)
        bought = sum(row[3] for row in rows)
        prices = [price for row in rows for price in row[5:7]]
        paid = price_range(prices) if prices else "—"
        name = f"{names[buyer]} ({buyer})"
        lines.append(f"| {name} | {rows[0][1]} | {requested} | {bought} | {bought / requested:.1%} | {paid} | {lot_prices(filled_asks[buyer])} | {lot_prices(ceiling_rejects[buyer])} |")
    return lines


def report(rounds, results, seeds, names, benchmark):
    lines = [
        "# Local coffee trading profile comparison",
        "",
        f"Replay covers {len(rounds)} of 6 settled rounds using {seeds:,} shared seeds per competition regime. Each profile uses the same starting stock and simulated rivals for every seed.",
        "",
        "Profiles are ranked by mean price realization (PR), which divides revenue including the 80% unsold payout by true inventory value. P10 is the 10th percentile across all scenarios.",
        "",
        "| Profile | Mean PR | P10 PR | Crowded PR | Base PR | Loose PR | Mean sacks sold | Mean total payout (THB) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    if len(rounds) < 6:
        lines[4:4] = ["This checkpoint projects the unsold payout immediately after the captured rounds. Rankings are provisional.", ""]
    ranking = []
    for profile, regimes in results.items():
        rows = [row for group in regimes.values() for row in group]
        values = sorted(row[0] for row in rows)
        pr = mean(values)
        regime_cells = " | ".join(f"{mean(row[0] for row in regimes[key]):.3f}" for key in REGIMES)
        ranking.append((pr, profile, f"| {profile} | {pr:.3f} | {values[(len(values)-1)//10]:.3f} | {regime_cells} | {mean(row[1] for row in rows):.1f} | {mean(row[2] for row in rows):,.0f} |"))
    lines.extend(line for _, _, line in sorted(ranking, reverse=True))
    _, winner, _ = max(ranking)
    winning_rows = [row for group in results[winner].values() for row in group]
    lines.extend([
        "",
        f"## {winner} by round",
        "",
        "| Round | Mean offered sacks | Mean sold sacks | Mean cumulative offer revenue (THB) |",
        "| --- | ---: | ---: | ---: |",
    ])
    for index, round_data in enumerate(rounds):
        counts = [row[3][index] for row in winning_rows]
        offered, sold, revenue = (mean(row[column] for row in counts) for column in range(3))
        lines.append(f"| {round_data['round']} | {offered:.1f} | {sold:.1f} | {revenue:,.0f} |")
    if benchmark is not None:
        lines.extend([
            "",
            "## Earlier sandbox run cross-check",
            "",
            "The same profiles were replayed on the earlier six-round capture. The two-run column gives each completed run equal weight.",
            "",
            "| Profile | New run PR | Earlier run PR | Two-run mean PR |",
            "| --- | ---: | ---: | ---: |",
        ])
        comparisons = []
        for name, groups in results.items():
            current_pr = mean(row[0] for group in groups.values() for row in group)
            prior_pr = mean(row[0] for group in benchmark[name].values() for row in group)
            combined = (current_pr + prior_pr) / 2
            line = f"| {name} | {current_pr:.3f} | {prior_pr:.3f} | {combined:.3f} |"
            comparisons.append((combined, line))
        lines.extend(line for _, line in sorted(comparisons, reverse=True))
    lines.extend([
        "",
        "## Profile settings",
        "",
        "Asks start at the listed multiples of each lot's formula estimate. Pace scales the fraction of remaining stock offered per round. Round 6 offers all eligible stock. Step-down profiles lower asks across rounds, and adaptive profiles also adjust by lot and buyer after their own fills or rejections.",
        "",
        "| Profile | Instant ask | Commercial ask | Pace | Final discount | Learns by buyer |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ])
    for profile in PROFILES:
        lines.append(f"| {profile.name} | {profile.instant:.1%} | {profile.commercial:.1%} | {profile.pace:g}× | {profile.finish_discount:.1%} | {'Yes' if profile.adaptive else '—'} |")
    lines.extend(buyer_prices(rounds, names))
    lines.extend([
        "",
        "## Replay assumptions",
        "",
        "The browser provides demand, sample eligibility, and aggregate market fills per request. Recorded T42 fills are subtracted from market fills to estimate rival volume. Rival bids and hidden ceilings are modeled as price-to-value ratios. The crowded and loose regimes shift those ratios by 0.035. Observed T42 fills and explicit ceiling rejections bound a simulated ceiling when they imply a consistent interval. Lot values vary by ±2% around the sample formula. The same sample eligibility applies in every scenario. The replay assumes no extra team-wide capacity cap.",
        "",
        "Completed rounds supply the modeled competition volumes. Profiles see only the open requests and their own prior fills when setting asks. These numbers compare profiles under the stated assumptions. Individual rival bids and actual buyer ceilings are unavailable from the page.",
    ])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, default=HERE / "coffee-market-new-run.json")
    parser.add_argument("--output", type=Path, default=HERE / "coffee-market-profile-results.md")
    parser.add_argument("--benchmark", type=Path, default=HERE / "coffee-market-prior-run.json")
    parser.add_argument("--seeds", type=int, default=300)
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error("--seeds must be positive")
    data = json.loads(args.replay.read_text(encoding="utf-8"))
    rounds, results = compare(data, args.seeds)
    benchmark = None
    if len(rounds) == 6 and args.benchmark.is_file():
        _, benchmark = compare(json.loads(args.benchmark.read_text(encoding="utf-8")), args.seeds)
    args.output.write_text(report(rounds, results, args.seeds, data["buyers"], benchmark), encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
