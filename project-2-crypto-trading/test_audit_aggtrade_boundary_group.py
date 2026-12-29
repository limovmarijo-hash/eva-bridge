import unittest
from decimal import Decimal

from eva_tick_causal_flow_v6 import BinanceAggTradeV6
from audit_aggtrade_boundary_group import audit_group


class AggTradeBoundaryGroupTests(unittest.TestCase):
    def setUp(self):
        self.aggregate = BinanceAggTradeV6(
            market_type="um",
            agg_id=3644187478,
            price=Decimal("10"),
            quantity=Decimal("0.3"),
            first_trade_id=100,
            last_trade_id=102,
            timestamp_us=23999964 * 1000,
            buyer_maker=True,
            best_match=None,
        )
        self.rows = [
            {"trade_id": 100, "price": Decimal("10"), "quantity": Decimal("0.1"),
             "quote_quantity": Decimal("1"), "timestamp_ms": 23999964, "buyer_maker": True},
            {"trade_id": 101, "price": Decimal("10"), "quantity": Decimal("0.1"),
             "quote_quantity": Decimal("1"), "timestamp_ms": 23999980, "buyer_maker": True},
            {"trade_id": 102, "price": Decimal("10"), "quantity": Decimal("0.1"),
             "quote_quantity": Decimal("1"), "timestamp_ms": 24000001, "buyer_maker": True},
        ]

    def audit(self, rows=None, aggregate=None):
        return audit_group(
            self.rows if rows is None else rows,
            self.aggregate if aggregate is None else aggregate,
            boundary_ms=24000000,
            expected_first_id=100,
            expected_last_id=102,
        )

    def test_reconstructs_exact_group_crossing_minute_boundary(self):
        report = self.audit()
        self.assertEqual(report["status"], "BOUNDARY_GROUP_VERIFIED")
        self.assertEqual(report["raw_constituent_count"], 3)
        self.assertEqual(report["raw_quantity_sum"], "0.3")
        self.assertEqual(report["raw_quote_quantity_sum"], "3")
        self.assertEqual(report["raw_constituents_before_boundary"], 2)
        self.assertEqual(report["raw_constituents_at_or_after_boundary"], 1)
        self.assertEqual(report["group_span_ms"], 37)
        self.assertTrue(report["aggregate_timestamp_equals_first_raw_timestamp"])

    def test_rejects_missing_or_noncontiguous_raw_constituent(self):
        with self.assertRaisesRegex(ValueError, "missing, duplicated"):
            self.audit(rows=[self.rows[0], self.rows[2]])

    def test_rejects_raw_quantity_mismatch(self):
        rows = [dict(row) for row in self.rows]
        rows[0]["quantity"] = Decimal("0.2")
        with self.assertRaisesRegex(ValueError, "quantity sum"):
            self.audit(rows=rows)

    def test_rejects_raw_quote_mismatch(self):
        rows = [dict(row) for row in self.rows]
        rows[0]["quote_quantity"] = Decimal("1.01")
        with self.assertRaisesRegex(ValueError, "quote sum"):
            self.audit(rows=rows)

    def test_rejects_price_or_side_mismatch(self):
        rows = [dict(row) for row in self.rows]
        rows[1]["price"] = Decimal("10.01")
        with self.assertRaisesRegex(ValueError, "price"):
            self.audit(rows=rows)
        rows = [dict(row) for row in self.rows]
        rows[1]["buyer_maker"] = False
        with self.assertRaisesRegex(ValueError, "side"):
            self.audit(rows=rows)

    def test_rejects_group_without_minute_boundary_crossing(self):
        rows = [dict(row) for row in self.rows]
        rows[-1]["timestamp_ms"] = 23999990
        with self.assertRaisesRegex(ValueError, "does not cross"):
            self.audit(rows=rows)

    def test_rejects_group_over_100ms(self):
        rows = [dict(row) for row in self.rows]
        rows[-1]["timestamp_ms"] = 24000080
        with self.assertRaisesRegex(ValueError, "more than 100 ms"):
            self.audit(rows=rows)

    def test_rejects_aggregate_timestamp_not_equal_to_first_raw_time(self):
        aggregate = BinanceAggTradeV6(
            market_type="um", agg_id=3644187478,
            price=Decimal("10"), quantity=Decimal("0.3"),
            first_trade_id=100, last_trade_id=102,
            timestamp_us=23999965 * 1000, buyer_maker=True, best_match=None,
        )
        with self.assertRaisesRegex(ValueError, "first raw constituent"):
            self.audit(aggregate=aggregate)


if __name__ == "__main__":
    unittest.main()
