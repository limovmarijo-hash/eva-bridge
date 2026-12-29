from __future__ import annotations

import datetime as dt
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from eva_tick_causal_flow_v6 import BinanceAggTradeV6
from audit_aggtrade_boundary_minute_attribution import _utc_epoch_ms
from audit_multiple_aggregate_boundary_attribution import audit_multiple_aggregate_boundary


class MultipleAggregateBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = _utc_epoch_ms("2026-12-20T14:02:00Z")
        self.groups = [
            BinanceAggTradeV6(
                market_type="um", agg_id=1, price=Decimal("10"), quantity=Decimal("0.200"),
                first_trade_id=100, last_trade_id=101,
                timestamp_us=(self.boundary - 20) * 1000, buyer_maker=True, best_match=None,
            ),
            BinanceAggTradeV6(
                market_type="um", agg_id=2, price=Decimal("20"), quantity=Decimal("0.300"),
                first_trade_id=200, last_trade_id=201,
                timestamp_us=(self.boundary - 30) * 1000, buyer_maker=False, best_match=None,
            ),
        ]
        self.raw_rows = [
            {"trade_id": 100, "price": Decimal("10"), "quantity": Decimal("0.010"),
             "quote_quantity": Decimal("0.100"), "timestamp_ms": self.boundary - 20, "buyer_maker": True},
            {"trade_id": 101, "price": Decimal("10"), "quantity": Decimal("0.190"),
             "quote_quantity": Decimal("1.900"), "timestamp_ms": self.boundary + 5, "buyer_maker": True},
            {"trade_id": 200, "price": Decimal("20"), "quantity": Decimal("0.020"),
             "quote_quantity": Decimal("0.400"), "timestamp_ms": self.boundary - 30, "buyer_maker": False},
            {"trade_id": 201, "price": Decimal("20"), "quantity": Decimal("0.280"),
             "quote_quantity": Decimal("5.600"), "timestamp_ms": self.boundary + 10, "buyer_maker": False},
        ]
        self.kline = {
            self.boundary - 60_000: {
                "base_volume": Decimal("0.030"), "quote_volume": Decimal("0.500"),
                "taker_buy_base": Decimal("0.020"), "taker_buy_quote": Decimal("0.400"),
            },
            self.boundary: {
                "base_volume": Decimal("0.470"), "quote_volume": Decimal("7.500"),
                "taker_buy_base": Decimal("0.280"), "taker_buy_quote": Decimal("5.600"),
            },
        }

    def run_audit(self, *, raw_rows=None, aggregates=None, kline=None, boundary=None):
        with (
            patch("audit_multiple_aggregate_boundary_attribution._agg_trade_rows",
                  return_value=(iter(self.groups if aggregates is None else aggregates), "aggsha")),
            patch("audit_multiple_aggregate_boundary_attribution._raw_trade_rows",
                  return_value=(iter(self.raw_rows if raw_rows is None else raw_rows), "rawsha")),
            patch("audit_multiple_aggregate_boundary_attribution.read_1m_klines",
                  return_value=(self.kline if kline is None else kline, {"sha256": "klinesha", "row_count": 1440})),
        ):
            return audit_multiple_aggregate_boundary(
                raw_archive=Path("raw.zip"), raw_sidecar=Path("raw.zip.CHECKSUM"),
                agg_archive=Path("agg.zip"), agg_sidecar=Path("agg.zip.CHECKSUM"),
                kline_archive=Path("kline.zip"), day="2026-12-20",
                symbol="SOLUSDT", boundary_utc=boundary or "2026-12-20T14:02:00Z",
            )

    def test_multiple_seller_and_buyer_groups_explain_all_four_metrics(self):
        report = self.run_audit()
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_MATCHED")
        self.assertEqual(report["candidate_aggregate_count"], 2)
        self.assertEqual(report["cross_boundary_aggregate_count"], 2)
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"][str(self.boundary - 60_000)]["base_volume"],
            "-0.470",
        )
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"][str(self.boundary)]["taker_buy_base"],
            "0.280",
        )

    def test_unexplained_residual_is_not_forced_to_match(self):
        changed = {key: dict(value) for key, value in self.kline.items()}
        changed[self.boundary]["base_volume"] += Decimal("0.001")
        report = self.run_audit(kline=changed)
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_NOT_EXPLAINED")

    def test_missing_raw_id_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "raw constituent IDs missing"):
            self.run_audit(raw_rows=self.raw_rows[:-1])

    def test_overlapping_candidate_ranges_fail_closed(self):
        overlap = [
            self.groups[0],
            BinanceAggTradeV6(
                market_type="um", agg_id=2, price=Decimal("20"), quantity=Decimal("0.300"),
                first_trade_id=101, last_trade_id=201,
                timestamp_us=(self.boundary - 30) * 1000, buyer_maker=False, best_match=None,
            ),
        ]
        with self.assertRaisesRegex(ValueError, "ranges overlap"):
            self.run_audit(aggregates=overlap)

    def test_non_boundary_minute_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "exact UTC minute"):
            self.run_audit(boundary="2026-12-20T14:02:01Z")

    def test_candidate_group_over_100ms_is_not_counted_as_explanation(self):
        rows = [dict(row) for row in self.raw_rows]
        rows[1]["timestamp_ms"] = self.boundary + 150
        report = self.run_audit(raw_rows=rows)
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_NOT_EXPLAINED")


if __name__ == "__main__":
    unittest.main()
