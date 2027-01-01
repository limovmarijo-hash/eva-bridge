"""Cycle 237: distinguish trade activity bounds from continuous stream coverage."""

import datetime as dt
import unittest
from decimal import Decimal

import bybit_btc_daily_archive_audit as audit


class TradeActivityBoundsTests(unittest.TestCase):
    def setUp(self):
        day = dt.date(2026, 12, 26)
        self.start_ms = int(
            dt.datetime.combine(day, dt.time.min, tzinfo=dt.timezone.utc).timestamp()
            * 1000
        )
        self.start_us = self.start_ms * 1000
        self.end_us = (self.start_ms + 86_400_000) * 1000 - 1

    def test_quiet_market_near_utc_close_does_not_fail_trade_data_gate(self):
        trades = {
            "first_timestamp": str(
                Decimal(self.start_us) / Decimal(1_000_000) + Decimal("0.0356")
            ),
            "last_timestamp": str(
                Decimal(self.end_us + 1) / Decimal(1_000_000) - Decimal("13.554899")
            ),
        }
        coverage = audit.audit_day_coverage("2026-12-26", trades, {})

        self.assertTrue(coverage["trade_timestamps_within_utc_day"])
        self.assertFalse(coverage["trade_coverage_ok"])
        self.assertEqual(coverage["trade_start_lag_us"], 35_600)
        self.assertEqual(coverage["trade_end_gap_us"], 13_554_899)

    def test_trade_timestamps_outside_utc_day_fail_activity_bounds(self):
        trades = {
            "first_timestamp": str(Decimal(self.start_us - 1) / Decimal(1_000_000)),
            "last_timestamp": str(Decimal(self.end_us) / Decimal(1_000_000)),
        }
        coverage = audit.audit_day_coverage("2026-12-26", trades, {})
        self.assertFalse(coverage["trade_timestamps_within_utc_day"])

    def test_reversed_trade_activity_bounds_fail_closed(self):
        trades = {
            "first_timestamp": str(Decimal(self.end_us) / Decimal(1_000_000)),
            "last_timestamp": str(Decimal(self.start_us) / Decimal(1_000_000)),
        }
        coverage = audit.audit_day_coverage("2026-12-26", trades, {})
        self.assertFalse(coverage["trade_timestamps_within_utc_day"])

    def test_missing_trade_timestamps_fail_closed(self):
        coverage = audit.audit_day_coverage("2026-12-26", {}, {})
        self.assertFalse(coverage["trade_timestamps_within_utc_day"])


if __name__ == "__main__":
    unittest.main()
