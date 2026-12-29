import unittest
from decimal import Decimal

from eva_tick_causal_flow_v6 import BinanceAggTradeV6
from discover_aggtrade_boundary_groups import (
    candidate_boundary_ms,
    discover_boundary_attributions,
)


class BoundaryCandidateDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = 24_000_000
        self.aggregate = BinanceAggTradeV6(
            market_type="um",
            agg_id=7,
            price=Decimal("10"),
            quantity=Decimal("6.056"),
            first_trade_id=100,
            last_trade_id=102,
            timestamp_us=23_999_964 * 1000,
            buyer_maker=True,
            best_match=None,
        )
        self.raw_rows = [
            {"trade_id": 100, "price": Decimal("10"), "quantity": Decimal("0.100"),
             "quote_quantity": Decimal("1.000"), "timestamp_ms": 23_999_964, "buyer_maker": True},
            {"trade_id": 101, "price": Decimal("10"), "quantity": Decimal("0.039"),
             "quote_quantity": Decimal("0.390"), "timestamp_ms": 23_999_980, "buyer_maker": True},
            {"trade_id": 102, "price": Decimal("10"), "quantity": Decimal("5.917"),
             "quote_quantity": Decimal("59.170"), "timestamp_ms": 24_000_001, "buyer_maker": True},
        ]
        self.aggregate_totals = {
            23_940_000: {
                "base_volume": Decimal("16.056"), "quote_volume": Decimal("160.560"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
            24_000_000: {
                "base_volume": Decimal("20"), "quote_volume": Decimal("200"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
        }
        self.kline_totals = {
            23_940_000: {
                "base_volume": Decimal("10.139"), "quote_volume": Decimal("101.390"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
            24_000_000: {
                "base_volume": Decimal("25.917"), "quote_volume": Decimal("259.170"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
        }
        # The target group alone cannot supply both minute totals. These two
        # ordinary, out-of-window aggregates complete the adjacent-minute
        # totals without becoming boundary candidates.
        self.background_aggregates = [
            BinanceAggTradeV6(
                market_type="um", agg_id=6, price=Decimal("10"), quantity=Decimal("10"),
                first_trade_id=1, last_trade_id=10, timestamp_us=23_950_000 * 1000,
                buyer_maker=True, best_match=None,
            ),
            BinanceAggTradeV6(
                market_type="um", agg_id=8, price=Decimal("10"), quantity=Decimal("20"),
                first_trade_id=200, last_trade_id=210, timestamp_us=24_010_000 * 1000,
                buyer_maker=True, best_match=None,
            ),
        ]

    def discover(self, rows=None, aggregates=None):
        return discover_boundary_attributions(
            self.raw_rows if rows is None else rows,
            [self.aggregate, *self.background_aggregates] if aggregates is None else aggregates,
            self.kline_totals,
            day_start_ms=0,
            day_end_ms=86_400_000,
        )

    def test_candidate_window_includes_exactly_100ms_before_boundary(self):
        self.assertEqual(candidate_boundary_ms(23_999_900, 86_400_000), 24_000_000)
        self.assertIsNone(candidate_boundary_ms(23_999_899, 86_400_000))
        self.assertIsNone(candidate_boundary_ms(24_000_000, 86_400_000))

    def test_discovers_and_matches_one_crossing_group(self):
        report = self.discover()
        self.assertEqual(report["status"], "BOUNDARY_MINUTE_ATTRIBUTION_MATCHED")
        self.assertEqual(report["candidate_aggtrade_count"], 1)
        self.assertEqual(report["crossing_group_count"], 1)
        self.assertEqual(report["verified_group_count"], 1)
        self.assertEqual(report["matched_boundary_count"], 1)
        self.assertEqual(report["unexplained_boundary_count"], 0)
        self.assertEqual(report["boundaries"][0]["group_count"], 1)
        self.assertEqual(report["groups"][0]["aggregate_id"], 7)
        self.assertEqual(report["groups"][0]["raw_at_or_after_boundary"]["base_volume"], "5.917")

    def test_combines_multiple_crossing_groups_at_the_same_boundary(self):
        second = BinanceAggTradeV6(
            market_type="um", agg_id=9, price=Decimal("10"), quantity=Decimal("1.000"),
            first_trade_id=103, last_trade_id=104, timestamp_us=23_999_970 * 1000,
            buyer_maker=True, best_match=None,
        )
        aggregates = [
            self.background_aggregates[0],
            self.aggregate,
            second,
            self.background_aggregates[1],
        ]
        rows = self.raw_rows + [
            {"trade_id": 103, "price": Decimal("10"), "quantity": Decimal("0.200"),
             "quote_quantity": Decimal("2.000"), "timestamp_ms": 23_999_970, "buyer_maker": True},
            {"trade_id": 104, "price": Decimal("10"), "quantity": Decimal("0.800"),
             "quote_quantity": Decimal("8.000"), "timestamp_ms": 24_000_010, "buyer_maker": True},
        ]
        klines = {
            23_940_000: {
                "base_volume": Decimal("10.339"), "quote_volume": Decimal("103.390"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
            24_000_000: {
                "base_volume": Decimal("26.717"), "quote_volume": Decimal("267.170"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
        }
        report = discover_boundary_attributions(
            rows, aggregates, klines, day_start_ms=0, day_end_ms=86_400_000,
        )
        self.assertEqual(report["status"], "BOUNDARY_MINUTE_ATTRIBUTION_MATCHED")
        self.assertEqual(report["verified_group_count"], 2)
        self.assertEqual(report["matched_boundary_count"], 1)
        boundary = report["boundaries"][0]
        self.assertEqual(boundary["group_count"], 2)
        self.assertEqual(boundary["raw_at_or_after_boundary"]["base_volume"], "6.717")
        self.assertTrue(all(
            value
            for metrics in boundary["metric_matches"].values()
            for value in metrics.values()
        ))

    def test_combines_incoming_and_outgoing_transfers_for_shared_minute(self):
        second = BinanceAggTradeV6(
            market_type="um", agg_id=9, price=Decimal("10"), quantity=Decimal("1.000"),
            first_trade_id=200, last_trade_id=201,
            timestamp_us=(self.boundary + 59_970) * 1000,
            buyer_maker=True, best_match=None,
        )
        aggregates = [
            self.background_aggregates[0],
            self.aggregate,
            BinanceAggTradeV6(
                market_type="um", agg_id=10, price=Decimal("10"), quantity=Decimal("20"),
                first_trade_id=150, last_trade_id=160,
                timestamp_us=(self.boundary + 10_000) * 1000,
                buyer_maker=True, best_match=None,
            ),
            second,
            BinanceAggTradeV6(
                market_type="um", agg_id=11, price=Decimal("10"), quantity=Decimal("30"),
                first_trade_id=300, last_trade_id=310,
                timestamp_us=(self.boundary + 70_000) * 1000,
                buyer_maker=True, best_match=None,
            ),
        ]
        rows = self.raw_rows + [
            {"trade_id": 200, "price": Decimal("10"), "quantity": Decimal("0.200"),
             "quote_quantity": Decimal("2.000"), "timestamp_ms": self.boundary + 59_970,
             "buyer_maker": True},
            {"trade_id": 201, "price": Decimal("10"), "quantity": Decimal("0.800"),
             "quote_quantity": Decimal("8.000"), "timestamp_ms": self.boundary + 60_010,
             "buyer_maker": True},
        ]
        klines = {
            self.boundary - 60_000: {
                "base_volume": Decimal("10.139"), "quote_volume": Decimal("101.390"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
            self.boundary: {
                "base_volume": Decimal("26.117"), "quote_volume": Decimal("261.170"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
            self.boundary + 60_000: {
                "base_volume": Decimal("30.800"), "quote_volume": Decimal("308.000"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
        }
        report = discover_boundary_attributions(
            rows, aggregates, klines, day_start_ms=0, day_end_ms=86_400_000,
        )
        self.assertEqual(report["status"], "BOUNDARY_MINUTE_ATTRIBUTION_MATCHED")
        self.assertEqual(report["boundary_count"], 2)
        self.assertEqual(report["matched_boundary_count"], 0)
        self.assertEqual(report["unexplained_boundary_count"], 2)
        self.assertEqual(report["affected_minute_count"], 3)
        self.assertEqual(report["matched_minute_count"], 3)
        self.assertEqual(report["unexplained_minute_count"], 0)
        middle = report["minute_attributions"][1]
        self.assertEqual(
            middle["predicted_kline_minus_aggtrade_delta"]["base_volume"], "5.117"
        )
        self.assertEqual(
            middle["observed_kline_minus_aggtrade_delta"]["base_volume"], "5.117"
        )

    def test_combined_minute_model_preserves_unexplained_residual(self):
        second = BinanceAggTradeV6(
            market_type="um", agg_id=9, price=Decimal("10"), quantity=Decimal("1.000"),
            first_trade_id=200, last_trade_id=201,
            timestamp_us=(self.boundary + 59_970) * 1000,
            buyer_maker=True, best_match=None,
        )
        aggregates = [
            self.background_aggregates[0], self.aggregate,
            BinanceAggTradeV6(
                market_type="um", agg_id=10, price=Decimal("10"), quantity=Decimal("20"),
                first_trade_id=150, last_trade_id=160,
                timestamp_us=(self.boundary + 10_000) * 1000,
                buyer_maker=True, best_match=None,
            ),
            second,
            BinanceAggTradeV6(
                market_type="um", agg_id=11, price=Decimal("10"), quantity=Decimal("30"),
                first_trade_id=300, last_trade_id=310,
                timestamp_us=(self.boundary + 70_000) * 1000,
                buyer_maker=True, best_match=None,
            ),
        ]
        rows = self.raw_rows + [
            {"trade_id": 200, "price": Decimal("10"), "quantity": Decimal("0.200"),
             "quote_quantity": Decimal("2.000"), "timestamp_ms": self.boundary + 59_970,
             "buyer_maker": True},
            {"trade_id": 201, "price": Decimal("10"), "quantity": Decimal("0.800"),
             "quote_quantity": Decimal("8.000"), "timestamp_ms": self.boundary + 60_010,
             "buyer_maker": True},
        ]
        klines = {
            self.boundary - 60_000: {
                "base_volume": Decimal("10.139"), "quote_volume": Decimal("101.390"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
            self.boundary: {
                "base_volume": Decimal("26.118"), "quote_volume": Decimal("261.170"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
            self.boundary + 60_000: {
                "base_volume": Decimal("30.800"), "quote_volume": Decimal("308.000"),
                "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0"),
            },
        }
        report = discover_boundary_attributions(
            rows, aggregates, klines, day_start_ms=0, day_end_ms=86_400_000,
        )
        self.assertEqual(report["status"], "BOUNDARY_MINUTE_ATTRIBUTION_REVIEW_REQUIRED")
        self.assertEqual(report["matched_minute_count"], 2)
        self.assertEqual(report["unexplained_minute_count"], 1)

    def test_ignores_complete_candidate_that_does_not_cross(self):
        rows = [dict(row, timestamp_ms=23_999_990) for row in self.raw_rows]
        report = self.discover(rows=rows)
        self.assertEqual(report["status"], "NO_BOUNDARY_CROSSING_GROUPS_FOUND")
        self.assertEqual(report["non_crossing_candidate_count"], 1)
        self.assertEqual(report["groups"], [])

    def test_rejects_missing_raw_constituent_ids(self):
        report = self.discover(rows=[self.raw_rows[0], self.raw_rows[2]])
        self.assertEqual(report["status"], "BOUNDARY_CANDIDATE_REVIEW_REQUIRED")
        self.assertEqual(report["rejected_group_count"], 1)
        self.assertEqual(report["groups"][0]["status"], "BOUNDARY_GROUP_REJECTED")

    def test_ignores_aggregates_outside_the_100ms_candidate_window(self):
        far_aggregate = BinanceAggTradeV6(
            market_type="um", agg_id=9, price=Decimal("10"), quantity=Decimal("6.056"),
            first_trade_id=100, last_trade_id=102, timestamp_us=23_999_899 * 1000,
            buyer_maker=True, best_match=None,
        )
        report = self.discover(aggregates=[far_aggregate])
        self.assertEqual(report["candidate_aggtrade_count"], 0)
        self.assertEqual(report["status"], "NO_BOUNDARY_CROSSING_GROUPS_FOUND")

    def test_rejects_overlapping_candidate_id_ranges(self):
        second = BinanceAggTradeV6(
            market_type="um", agg_id=9, price=Decimal("10"), quantity=Decimal("1"),
            first_trade_id=102, last_trade_id=103, timestamp_us=23_999_970 * 1000,
            buyer_maker=True, best_match=None,
        )
        with self.assertRaisesRegex(ValueError, "ranges overlap"):
            self.discover(aggregates=[self.aggregate, second])


if __name__ == "__main__":
    unittest.main()
