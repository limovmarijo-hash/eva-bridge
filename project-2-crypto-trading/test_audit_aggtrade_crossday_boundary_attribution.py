from __future__ import annotations

import datetime as dt
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from eva_tick_causal_flow_v6 import BinanceAggTradeV6
from audit_aggtrade_crossday_boundary_attribution import audit_crossday_archives
from audit_aggtrade_boundary_minute_attribution import _utc_epoch_ms


class CrossdayBoundaryAttributionTests(unittest.TestCase):
    def setUp(self):
        self.boundary = _utc_epoch_ms("2026-12-21T00:00:00Z")
        self.aggregate = BinanceAggTradeV6(
            market_type="um", agg_id=3641938655,
            price=Decimal("10"), quantity=Decimal("0.216"),
            first_trade_id=100, last_trade_id=106,
            timestamp_us=(self.boundary - 24) * 1000, buyer_maker=True, best_match=None,
        )
        self.raw_before = [
            {"trade_id": 100, "price": Decimal("10"), "quantity": Decimal("0.001"),
             "quote_quantity": Decimal("0.010"), "timestamp_ms": self.boundary - 24, "buyer_maker": True},
            {"trade_id": 101, "price": Decimal("10"), "quantity": Decimal("0.001"),
             "quote_quantity": Decimal("0.010"), "timestamp_ms": self.boundary - 20, "buyer_maker": True},
        ]
        self.raw_after = [
            {"trade_id": 102, "price": Decimal("10"), "quantity": Decimal("0.050"),
             "quote_quantity": Decimal("0.500"), "timestamp_ms": self.boundary + 1, "buyer_maker": True},
            {"trade_id": 103, "price": Decimal("10"), "quantity": Decimal("0.040"),
             "quote_quantity": Decimal("0.400"), "timestamp_ms": self.boundary + 5, "buyer_maker": True},
            {"trade_id": 104, "price": Decimal("10"), "quantity": Decimal("0.040"),
             "quote_quantity": Decimal("0.400"), "timestamp_ms": self.boundary + 10, "buyer_maker": True},
            {"trade_id": 105, "price": Decimal("10"), "quantity": Decimal("0.040"),
             "quote_quantity": Decimal("0.400"), "timestamp_ms": self.boundary + 14, "buyer_maker": True},
            {"trade_id": 106, "price": Decimal("10"), "quantity": Decimal("0.044"),
             "quote_quantity": Decimal("0.440"), "timestamp_ms": self.boundary + 18, "buyer_maker": True},
        ]
        self.agg_before = [
            BinanceAggTradeV6(
                market_type="um", agg_id=1, price=Decimal("10"), quantity=Decimal("8"),
                first_trade_id=1, last_trade_id=10, timestamp_us=(self.boundary - 1000) * 1000,
                buyer_maker=True, best_match=None,
            ),
            BinanceAggTradeV6(
                market_type="um", agg_id=2, price=Decimal("10"), quantity=Decimal("2"),
                first_trade_id=11, last_trade_id=20, timestamp_us=(self.boundary - 900) * 1000,
                buyer_maker=False, best_match=None,
            ),
            self.aggregate,
        ]
        self.agg_after = [
            BinanceAggTradeV6(
                market_type="um", agg_id=3, price=Decimal("10"), quantity=Decimal("17"),
                first_trade_id=200, last_trade_id=210, timestamp_us=(self.boundary + 100) * 1000,
                buyer_maker=True, best_match=None,
            ),
            BinanceAggTradeV6(
                market_type="um", agg_id=4, price=Decimal("10"), quantity=Decimal("3"),
                first_trade_id=211, last_trade_id=220, timestamp_us=(self.boundary + 200) * 1000,
                buyer_maker=False, best_match=None,
            ),
        ]
        self.kline_before = {
            self.boundary - 60_000: {
                "base_volume": Decimal("10.002"), "quote_volume": Decimal("100.020"),
                "taker_buy_base": Decimal("2"), "taker_buy_quote": Decimal("20"),
            }
        }
        self.kline_after = {
            self.boundary: {
                "base_volume": Decimal("20.214"), "quote_volume": Decimal("202.140"),
                "taker_buy_base": Decimal("3"), "taker_buy_quote": Decimal("30"),
            }
        }

    def run_audit(self, *, raw_before=None, raw_after=None, aggregate_after=None, agg_before=None, kline_before=None, kline_after=None,
                  day_before="2026-12-20", day_after="2026-12-21",
                  boundary="2026-12-21T00:00:00Z"):
        with (
            patch("audit_aggtrade_crossday_boundary_attribution._raw_trade_rows",
                  side_effect=[(iter(self.raw_before if raw_before is None else raw_before), "raw20"), (iter(self.raw_after if raw_after is None else raw_after), "raw21")]),
            patch("audit_aggtrade_crossday_boundary_attribution._agg_trade_rows",
                  side_effect=[(iter(self.agg_before if agg_before is None else agg_before), "agg20"), (iter(self.agg_after if aggregate_after is None else aggregate_after), "agg21")]),
            patch("audit_aggtrade_crossday_boundary_attribution.read_1m_klines",
                  side_effect=[
                      (self.kline_before if kline_before is None else kline_before, {"sha256": "kline20", "row_count": 1440}),
                      (self.kline_after if kline_after is None else kline_after, {"sha256": "kline21", "row_count": 1440}),
                  ]),
        ):
            return audit_crossday_archives(
                raw_before_archive=Path("raw20.zip"), raw_before_sidecar=Path("raw20.zip.CHECKSUM"),
                raw_after_archive=Path("raw21.zip"), raw_after_sidecar=Path("raw21.zip.CHECKSUM"),
                agg_before_archive=Path("agg20.zip"), agg_before_sidecar=Path("agg20.zip.CHECKSUM"),
                agg_after_archive=Path("agg21.zip"), agg_after_sidecar=Path("agg21.zip.CHECKSUM"),
                kline_before_archive=Path("kline20.zip"), kline_after_archive=Path("kline21.zip"),
                day_before=day_before, day_after=day_after, symbol="BTCUSDT",
                aggregate_id=3641938655, expected_first_id=100, expected_last_id=106,
                boundary_utc=boundary,
            )

    def test_crossday_raw_split_explains_midnight_delta(self):
        report = self.run_audit()
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_MATCHED")
        self.assertEqual(report["raw_before_boundary"]["base_volume"], "0.002")
        self.assertEqual(report["raw_at_or_after_boundary"]["base_volume"], "0.214")
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"][str(self.boundary - 60_000)]["base_volume"],
            "-0.214",
        )
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"][str(self.boundary)]["base_volume"],
            "0.214",
        )

    def test_aggregate_timestamp_may_differ_within_the_same_minute(self):
        from dataclasses import replace
        aggregate = replace(
            self.aggregate,
            timestamp_us=(self.boundary - 10) * 1000,
        )
        report = self.run_audit(agg_before=[
            self.agg_before[0], self.agg_before[1], aggregate
        ])
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_MATCHED")
        self.assertFalse(report["aggregate_timestamp_matches_first_raw"])
        self.assertEqual(report["aggregate_minute_assignment"], "previous_minute")

    def test_buyer_aggressor_crossday_split_updates_taker_buy_metrics(self):
        from dataclasses import replace
        raw_before = [dict(row, buyer_maker=False) for row in self.raw_before]
        raw_after = [dict(row, buyer_maker=False) for row in self.raw_after]
        aggregate = replace(self.aggregate, buyer_maker=False)
        agg_before = [self.agg_before[0], self.agg_before[1], aggregate]
        kline_before = {key: dict(value) for key, value in self.kline_before.items()}
        kline_after = {key: dict(value) for key, value in self.kline_after.items()}
        kline_before[self.boundary - 60_000]["taker_buy_base"] = Decimal("2.002")
        kline_before[self.boundary - 60_000]["taker_buy_quote"] = Decimal("20.020")
        kline_after[self.boundary]["taker_buy_base"] = Decimal("3.214")
        kline_after[self.boundary]["taker_buy_quote"] = Decimal("32.140")

        report = self.run_audit(
            raw_before=raw_before, raw_after=raw_after,
            agg_before=agg_before, kline_before=kline_before,
            kline_after=kline_after,
        )
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_MATCHED")
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"][str(self.boundary - 60_000)]["taker_buy_base"],
            "-0.214",
        )
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"][str(self.boundary)]["taker_buy_base"],
            "0.214",
        )
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"][str(self.boundary - 60_000)]["taker_buy_quote"],
            "-2.140",
        )
        self.assertEqual(
            report["observed_kline_minus_aggtrade_delta"][str(self.boundary)]["taker_buy_quote"],
            "2.140",
        )

    def test_group_not_crossing_boundary_is_not_claimed_as_explanation(self):
        rows = [
            dict(row, timestamp_ms=row["timestamp_ms"] - 100)
            for row in self.raw_before + self.raw_after
        ]
        with (
            patch("audit_aggtrade_crossday_boundary_attribution._raw_trade_rows",
                  side_effect=[(iter(rows), "raw20"), (iter([]), "raw21")]),
            patch("audit_aggtrade_crossday_boundary_attribution._agg_trade_rows",
                  side_effect=[(iter(self.agg_before), "agg20"), (iter(self.agg_after), "agg21")]),
            patch("audit_aggtrade_crossday_boundary_attribution.read_1m_klines",
                  side_effect=[
                      (self.kline_before, {"sha256": "kline20", "row_count": 1440}),
                      (self.kline_after, {"sha256": "kline21", "row_count": 1440}),
                  ]),
        ):
            report = audit_crossday_archives(
                raw_before_archive=Path("raw20.zip"), raw_before_sidecar=Path("raw20.zip.CHECKSUM"),
                raw_after_archive=Path("raw21.zip"), raw_after_sidecar=Path("raw21.zip.CHECKSUM"),
                agg_before_archive=Path("agg20.zip"), agg_before_sidecar=Path("agg20.zip.CHECKSUM"),
                agg_after_archive=Path("agg21.zip"), agg_after_sidecar=Path("agg21.zip.CHECKSUM"),
                kline_before_archive=Path("kline20.zip"), kline_after_archive=Path("kline21.zip"),
                day_before="2026-12-20", day_after="2026-12-21", symbol="BTCUSDT",
                aggregate_id=3641938655, expected_first_id=100, expected_last_id=106,
                boundary_utc="2026-12-21T00:00:00Z",
            )
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_NOT_EXPLAINED")
        self.assertFalse(report["group_crosses_boundary"])

    def test_unexplained_residual_is_reported_not_forced_to_match(self):
        changed = dict(self.kline_after)
        changed[self.boundary] = dict(changed[self.boundary])
        changed[self.boundary]["base_volume"] += Decimal("0.001")
        report = self.run_audit(kline_after=changed)
        self.assertEqual(report["status"], "BOUNDARY_ATTRIBUTION_NOT_EXPLAINED")

    def test_missing_raw_constituent_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "missing, duplicated"):
            self.run_audit(raw_after=self.raw_after[:-1])

    def test_target_aggregate_must_be_unique_across_both_days(self):
        with self.assertRaisesRegex(ValueError, "exactly one target aggregate"):
            self.run_audit(aggregate_after=[self.aggregate])

    def test_archive_dates_must_be_consecutive(self):
        with self.assertRaisesRegex(ValueError, "consecutive UTC days"):
            self.run_audit(day_before="2026-12-20", day_after="2026-12-22")

    def test_boundary_must_be_midnight_of_second_day(self):
        with self.assertRaisesRegex(ValueError, "midnight UTC"):
            self.run_audit(boundary="2026-12-21T00:01:00Z")


if __name__ == "__main__":
    unittest.main()
