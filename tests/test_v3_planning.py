import unittest
from dataclasses import replace
from decimal import Decimal

import pandas as pd

from dashboard import v3_config
from dashboard.field_catalog import BUYER_GROUPS, LOT_GROUPS, read_record
from dashboard.matching import Allocation
from dashboard.planning import DEFAULT_GOALS, ObservedPrice, PlanningSnapshot, build_bid_plans
from dashboard.practice_market import PracticeMarket
from dashboard.recorded_market import capture_snapshot


def lot(lot_id, process, weight=1):
    return read_record({"lot_id": lot_id, "process": process, "remaining_sacks": 1,
                        "sack_weight_kg": weight, "baseline_v": 75}, LOT_GROUPS)


def buyer(buyer_id, process):
    return read_record({"buyer_id": buyer_id, "required_process": process, "demand_sacks": 1}, BUYER_GROUPS)


class TestV3Planning(unittest.TestCase):
    def test_practice_produces_three_distinct_plans_for_the_same_buyers(self):
        snapshot = PracticeMarket().snapshot()
        available = {"B1_SPECIALTY_ROASTER", "B2_CAFE_CHAIN", "B5_INSTANT_FACTORY"}
        snapshot = replace(snapshot, buyers=[row for row in snapshot.buyers if row["buyer_id"] in available])
        result = v3_config.plan_snapshot(snapshot)
        self.assertEqual([plan.goals[0] for plan in result.plans], [
            "Most sacks", "Highest offer total", "Best spread",
        ])
        self.assertEqual([plan.offer_total for plan in result.plans], [
            Decimal("14400"), Decimal("19500"), Decimal("18000"),
        ])
        self.assertTrue(all(plan.sacks == 3 for plan in result.plans))

    def test_highest_offer_total_can_choose_fewer_sacks(self):
        snapshot = PlanningSnapshot(
            [lot("A", "wet"), lot("B", "dry")], [buyer("X", "ANY"), buyer("Y", "wet")], 1, 2,
            (ObservedPrice(300, 1, "Board", buyer_id="X", lot_id="A"),
             ObservedPrice(100, 1, "Board", buyer_id="Y", lot_id="A"),
             ObservedPrice(100, 1, "Board", buyer_id="X", lot_id="B")),
        )
        options = build_bid_plans(snapshot)
        volume, value = options.plans
        self.assertEqual(volume.sacks, 2)
        self.assertEqual(volume.offer_total, 200)
        self.assertEqual(value.sacks, 1)
        self.assertEqual(value.offer_total, 300)
        self.assertEqual(value.goals, ("Highest offer total", "Best spread"))

    def test_missing_weights_keep_rates_and_preclude_thb_totals(self):
        snapshot = PlanningSnapshot(
            [lot("A", "dry", weight=None)], [buyer("X", "ANY")], 1, 1,
            (ObservedPrice(83, 1, "Board", buyer_id="X"),),
        )
        options = build_bid_plans(snapshot)
        plan = options.plans[0]
        self.assertEqual(plan.goals, ("Most sacks", "Best spread"))
        self.assertIsNone(plan.offer_total)
        self.assertEqual(plan.bids[0].candidate.spread_per_kg, 8)
        self.assertTrue(any("sack weight" in message for message in options.notices))
        unpriced = build_bid_plans(replace(snapshot, prices=()))
        self.assertIsNone(unpriced.plans[0].bids[0].draft_row()["price_per_kg"])

    def test_capture_uses_the_latest_compatible_price_and_excludes_same_round_results(self):
        lots = pd.DataFrame([{"round": 2, **lot("A", "dry")}])
        buyers = pd.DataFrame([{"round": 2, **buyer("X", "ANY"), "target_value": 900}])
        events = pd.DataFrame([
            {"round": 1, "event_type": "ROUND_SETTLEMENT", "payload": {"clearing_prices": {"X": 99}}},
            {"round": 2, "event_type": "BOARD_POLL", "payload": {
                "latest_price_per_kg": 105, "buyers": [{"id": "X", "latest_price_per_kg": 110}],
            }},
            {"round": 2, "event_type": "ROUND_SETTLEMENT", "payload": {"clearing_prices": {"X": 999}}},
            {"round": 3, "event_type": "BOARD_POLL", "payload": {"latest_price_per_kg": 1000}},
        ])
        snapshot = capture_snapshot({"lots_df": lots, "buyers_df": buyers, "raw_df": events}, 2, 3)
        plan = build_bid_plans(snapshot).plans[0]
        self.assertEqual(plan.bids[0].draft_row()["price_per_kg"], 110)
        self.assertEqual(plan.bids[0].candidate.price.source, "Board observation · R2")
        self.assertEqual(sorted(price.thb_per_kg for price in snapshot.prices), [99, 105, 110])

    def test_a_custom_goal_cannot_overallocate_stock(self):
        snapshot = PlanningSnapshot(
            [lot("A", "dry")], [buyer("X", "ANY"), buyer("Y", "ANY")], 1, 3,
        )

        def overallocated(candidates, buyers, cap):
            return [Allocation(item.match, 1) for item in candidates], None

        result = build_bid_plans(snapshot, goals=(*DEFAULT_GOALS, ("Custom goal", overallocated)))
        self.assertEqual(result.plans[0].sacks, 1)
        self.assertEqual(result.plans[0].goals, ("Most sacks",))
        self.assertTrue(any("Custom goal" in message for message in result.notices))
