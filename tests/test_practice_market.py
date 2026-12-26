import unittest

from dashboard.practice_market import PracticeMarket


def specialty_bid(sacks: int, price: float) -> dict:
    return {
        "buyer_id": "B1_SPECIALTY_ROASTER", "lot_id": "LOT_SPECIALTY_WET",
        "sacks": sacks, "price_per_kg": price,
    }


class TestPracticeMarket(unittest.TestCase):
    def test_settlement_changes_stock_once_and_advances(self):
        market = PracticeMarket()
        with self.assertRaises(ValueError):
            market.advance()
        market.submit([specialty_bid(3, 120)])
        self.assertFalse(market.settled)
        self.assertEqual(market.stock["LOT_SPECIALTY_WET"], 12)
        with self.assertRaises(ValueError):
            market.submit([specialty_bid(3, 120)])
        market.record_fills([3])
        self.assertEqual(market.history[1][0].sacks_sold, 3)
        self.assertEqual(market.stock["LOT_SPECIALTY_WET"], 9)
        with self.assertRaises(ValueError):
            market.record_fills([3])
        market.advance()
        self.assertEqual(market.round_number, 2)
        self.assertFalse(market.settled)
        self.assertEqual(market.stock["LOT_SPECIALTY_WET"], 9)

    def test_invalid_drafts_leave_the_open_round_untouched(self):
        market = PracticeMarket()
        stock = market.stock.copy()
        with self.assertRaisesRegex(ValueError, "3 sacks"):
            market.submit([specialty_bid(2, 120), specialty_bid(2, 120)])
        with self.assertRaisesRegex(ValueError, "meets the buyer requirements"):
            market.submit([{**specialty_bid(1, 120), "lot_id": "LOT_COMMERCIAL_DRY"}])
        self.assertFalse(market.settled)
        self.assertFalse(market.pending)
        self.assertEqual(market.stock, stock)

    def test_price_does_not_determine_fill(self):
        market = PracticeMarket()
        market.submit([specialty_bid(1, 300)])
        self.assertEqual(market.suggested_fills(), [1])
        market.record_fills([0])
        fill = market.history[1][0]
        self.assertEqual(fill.outcome, "Unfilled")
        self.assertEqual(fill.sacks_sold, 0)
        self.assertEqual(market.stock["LOT_SPECIALTY_WET"], 12)

    def test_latest_demo_price_changes_while_reference_stays_fixed(self):
        market = PracticeMarket()
        market.pass_round()
        market.advance()
        quote = next(price for price in market.snapshot().prices if price.buyer_id == "B1_SPECIALTY_ROASTER")
        self.assertEqual(quote.thb_per_kg, 127.40)
        market.submit([specialty_bid(3, quote.thb_per_kg)])
        market.record_fills([2])
        self.assertEqual(market.history[2][0].reference_value, 120)
        self.assertEqual(market.history[2][0].sacks_sold, 2)

    def test_pass_and_partial_fills_respect_remaining_demand(self):
        market = PracticeMarket()
        for _ in range(market.round_count - 1):
            market.pass_round()
            market.advance()
        market.submit([specialty_bid(1, 120), specialty_bid(2, 119)])
        self.assertEqual(market.suggested_fills(), [1, 0])
        with self.assertRaisesRegex(ValueError, "exceed the demand"):
            market.record_fills([1, 1])
        self.assertEqual(market.stock["LOT_SPECIALTY_WET"], 12)
        self.assertFalse(market.settled)
        market.record_fills([0, 1])
        fills = market.history[market.round_count]
        self.assertTrue(market.complete)
        self.assertEqual([fill.sacks_sold for fill in fills], [0, 1])
        self.assertEqual([fill.outcome for fill in fills], ["Unfilled", "Partial fill"])
        self.assertEqual(market.stock["LOT_SPECIALTY_WET"], 11)
