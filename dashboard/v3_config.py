"""Local bindings for swapping inventory, matching, and ranking in dashboard v3."""
from dashboard.matching import filter_matches
from dashboard.planning import DEFAULT_GOALS, PlanningSnapshot, build_bid_plans
from dashboard.recorded_market import capture_snapshot
from scripts.generate_mock_stream import MOCK_ROUND_CAP, mock_profiles

DASHBOARD_VERSION = "3.0.0"

load_snapshot = capture_snapshot
match_lots = filter_matches
PLAN_GOALS = DEFAULT_GOALS

load_practice_profiles = mock_profiles
PRACTICE_ROUND_CAP = MOCK_ROUND_CAP
PRACTICE_SACK_WEIGHT_KG = 50.0
PRACTICE_PRICE_INDEX = (1.00, 0.98, 1.04, 1.02, 1.08, 1.05)
PRACTICE_START_PRICES = {
    "B1_SPECIALTY_ROASTER": 130.0,
    "B2_CAFE_CHAIN": 120.0,
    "B3_EXPORTER_HUB": 106.0,
    "B4_COMMERCIAL_CAN": 91.0,
    "B5_INSTANT_FACTORY": 96.0,
}


def plan_snapshot(snapshot: PlanningSnapshot):
    return build_bid_plans(snapshot, matcher=match_lots, goals=PLAN_GOALS)
