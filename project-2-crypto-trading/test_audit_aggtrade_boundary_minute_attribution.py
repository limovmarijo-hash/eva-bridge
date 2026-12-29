import unittest
from decimal import Decimal

from eva_tick_causal_flow_v6 import BinanceAggTradeV6
from audit_aggtrade_boundary_minute_attribution import audit_attribution


class BoundaryMinuteAttributionTests(unittest.TestCase):
    def setUp(self):
        self.aggregate = BinanceAggTradeV6(
            market_type="um", agg_id=3644187478,
            price=Decimal("10"), quantity=Decimal("6.056"),
            first_trade_id=100, last_trade_id=102,
            timestamp_us=23999964 * 1000, buyer_maker=True, best_match=None,
        )
        self.rows = [
            {"trade_id": 100, "price": Decimal("10"), "quantity": Decimal("0.100"),
             "quote_quantity": Decimal("1.000"), "timestamp_ms": 23999964, "buyer_maker": True},
            {"trade_id": 101, "price": Decimal("10"), "quantity": Decimal("0.039"),
             "quote_quantity": Decimal("0.390"), "timestamp_ms": 23999980, "buyer_maker": True},
            {"trade_id": 102, "price": Decimal("10"), "quantity": Decimal("5.917"),
             "quote_quantity": Decimal("59.170"), "timestamp_ms": 24000001, "buyer_maker": True},
        ]
        self.aggregate_minutes = {
            23940000: {
                "base_volume": Decimal("16.056"), "quote_volume": Decimal("160.560"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
            24000000: {
                "base_volume": Decimal("20"), "quote_volume": Decimal("200"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
        }
        self.kline_minutes = {
            23940000: {
                "base_volume": Decimal("10.139"), "quote_volume": Decimal("101.390"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
            24000000: {
                "base_volume": Decimal("25.917"), "quote_volume": Decimal("259.170"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
        }

    def audit(self, rows=None, aggregate=None, aggregate_minutes=None, kline_minutes=None):
        return audit_attribution(
            self.rows if rows is None else rows,
            self.aggregate if aggregate is None else aggregate,
            boundary_ms=24000000,
            expected_first_id=100,
            expected_last_id=102,
            aggregate_minute_totals=self.aggregate_minutes if aggregate_minutes is None else aggregate_minutes,
            kline_minute_totals=self.kline_minutes if kline_minutes is None else kline_minutes,
        )

    def test_exact_raw_split_explains_both_adjacent_minute_deltas(self):
        report = self.audit()
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_MATCHED")
        self.assertEqual(report["raw_before_boundary"]["base_volume"], "0.139")
        self.assertEqual(report["raw_at_or_after_boundary"]["base_volume"], "5.917")
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"]["23940000"]["base_volume"],
            "-5.917",
        )
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"]["24000000"]["base_volume"],
            "5.917",
        )

    def test_rejects_non_contiguous_raw_ids(self):
        with self.assertRaisesRegex(ValueError, "missing, duplicated"):
            self.audit(rows=[self.rows[0], self.rows[2]])

    def test_rejects_raw_quantity_or_quote_mismatch(self):
        rows = [dict(row) for row in self.rows]
        rows[0]["quantity"] = Decimal("0.101")
        with self.assertRaisesRegex(ValueError, "quantity sum"):
            self.audit(rows=rows)
        rows = [dict(row) for row in self.rows]
        rows[0]["quote_quantity"] = Decimal("1.001")
        with self.assertRaisesRegex(ValueError, "quote sum"):
            self.audit(rows=rows)

    def test_rejects_group_without_both_sides_of_boundary(self):
        rows = [dict(row) for row in self.rows]
        rows[-1]["timestamp_ms"] = 23999999
        with self.assertRaisesRegex(ValueError, "both sides"):
            self.audit(rows=rows)

    def test_rejects_group_over_100ms(self):
        rows = [dict(row) for row in self.rows]
        rows[-1]["timestamp_ms"] = 24000080
        with self.assertRaisesRegex(ValueError, "more than 100 ms"):
            self.audit(rows=rows)

    def test_rejects_aggregate_timestamp_not_first_raw_timestamp(self):
        aggregate = BinanceAggTradeV6(
            market_type="um", agg_id=3644187478,
            price=Decimal("10"), quantity=Decimal("6.056"),
            first_trade_id=100, last_trade_id=102,
            timestamp_us=23999965 * 1000, buyer_maker=True, best_match=None,
        )
        with self.assertRaisesRegex(ValueError, "first raw"):
            self.audit(aggregate=aggregate)

    def test_reports_when_other_deltas_remain_unexplained(self):
        klines = {key: dict(value) for key, value in self.kline_minutes.items()}
        klines[23940000]["base_volume"] += Decimal("0.001")
        report = self.audit(kline_minutes=klines)
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_NOT_EXPLAINED")
        self.assertFalse(report["metric_matches"]["23940000"]["base_volume"])

    def test_taker_buy_split_is_predicted_for_buyer_aggressor(self):
        aggregate = BinanceAggTradeV6(
            market_type="um", agg_id=3644187478,
            price=Decimal("10"), quantity=Decimal("6.056"),
            first_trade_id=100, last_trade_id=102,
            timestamp_us=23999964 * 1000, buyer_maker=False, best_match=None,
        )
        agg = {key: dict(value) for key, value in self.aggregate_minutes.items()}
        klines = {key: dict(value) for key, value in self.kline_minutes.items()}
        agg[23940000]["taker_buy_base"] = Decimal("6.056")
        agg[23940000]["taker_buy_quote"] = Decimal("60.560")
        klines[23940000]["taker_buy_base"] = Decimal("0.139")
        klines[23940000]["taker_buy_quote"] = Decimal("1.390")
        klines[24000000]["taker_buy_base"] = Decimal("5.917")
        klines[24000000]["taker_buy_quote"] = Decimal("59.170")
        rows = [dict(row, buyer_maker=False) for row in self.rows]
        report = self.audit(rows=rows, aggregate=aggregate, aggregate_minutes=agg, kline_minutes=klines)
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_MATCHED")
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"]["23940000"]["taker_buy_base"],
            "-5.917",
        )


if __name__ == "__main__":
    unittest.main()
