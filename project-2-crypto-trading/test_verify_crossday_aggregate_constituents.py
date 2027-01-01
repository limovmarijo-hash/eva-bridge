import unittest
from decimal import Decimal
from verify_crossday_aggregate_constituents import verify_aggregate_constituents


class CrossDayAggregateConstituentTests(unittest.TestCase):
    def setUp(self):
        self.aggregate = {
            "agg_trade_id": 7, "first_trade_id": 100, "last_trade_id": 102,
            "timestamp_ms": 1798847999950,  # 2027-01-01 23:59:59.950 UTC
            "price": "100.00", "quantity": "0.5", "buyer_maker": True,
        }
        self.previous_rows = [{
            "trade_id": 100, "timestamp_ms": 1798847999970,
            "price": Decimal("100.00"), "quantity": Decimal("0.1"),
            "quote_quantity": Decimal("10.00"), "buyer_maker": True,
        }]
        self.current_rows = [
            {"trade_id": 101, "timestamp_ms": 1798848000010, "price": Decimal("100.00"),
             "quantity": Decimal("0.2"), "quote_quantity": Decimal("20.00"), "buyer_maker": True},
            {"trade_id": 102, "timestamp_ms": 1798848000040, "price": Decimal("100.00"),
             "quantity": Decimal("0.2"), "quote_quantity": Decimal("20.00"), "buyer_maker": True},
        ]

    def test_exact_constituents_reconstruct_boundary_aggregate(self):
        result = verify_aggregate_constituents(self.aggregate, self.previous_rows, self.current_rows,
                                               "2027-01-01", "2027-01-02")
        self.assertEqual(result["constituent_count"], 3)
        self.assertEqual(result["previous_day_constituents"], 1)
        self.assertEqual(result["current_day_constituents"], 2)
        self.assertEqual(result["constituent_delta_ms_min"], 20)
        self.assertEqual(result["constituent_delta_ms_max"], 90)
        self.assertEqual(result["quantity_sum"], "0.5")

    def test_rejects_missing_trade_id_inside_aggregate_range(self):
        with self.assertRaisesRegex(ValueError, "aggregate_constituent_ids_not_complete"):
            verify_aggregate_constituents(self.aggregate, [], self.current_rows, "2027-01-01", "2027-01-02")

    def test_rejects_quantity_mismatch(self):
        changed = [dict(row) for row in self.current_rows]
        changed[0]["quantity"] = Decimal("0.19")
        changed[0]["quote_quantity"] = Decimal("19.00")
        with self.assertRaisesRegex(ValueError, "aggregate_constituent_quantity_mismatch"):
            verify_aggregate_constituents(self.aggregate, self.previous_rows, changed, "2027-01-01", "2027-01-02")

    def test_rejects_timestamp_outside_100ms_window(self):
        changed = [dict(row) for row in self.current_rows]
        changed[1]["timestamp_ms"] = 1798848000050
        with self.assertRaisesRegex(ValueError, "aggregate_constituent_outside_100ms_window"):
            verify_aggregate_constituents(self.aggregate, self.previous_rows, changed, "2027-01-01", "2027-01-02")

    def test_rejects_price_and_taking_side_mismatch(self):
        changed = [dict(row) for row in self.current_rows]
        changed[0]["price"] = Decimal("100.01")
        with self.assertRaisesRegex(ValueError, "aggregate_constituent_price_mismatch"):
            verify_aggregate_constituents(self.aggregate, self.previous_rows, changed, "2027-01-01", "2027-01-02")
        changed[0]["price"] = Decimal("100.00")
        changed[0]["buyer_maker"] = False
        with self.assertRaisesRegex(ValueError, "aggregate_constituent_side_mismatch"):
            verify_aggregate_constituents(self.aggregate, self.previous_rows, changed, "2027-01-01", "2027-01-02")


if __name__ == "__main__":
    unittest.main()
