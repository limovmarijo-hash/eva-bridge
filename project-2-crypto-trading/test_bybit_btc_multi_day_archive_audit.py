"""Offline contract tests for the multi-day BTCUSDT archive audit."""
import unittest

from bybit_btc_multi_day_archive_audit import (
    assess_cross_day_ordering,
    assess_day,
    build_date_range,
)


class MultiDayArchiveAuditTests(unittest.TestCase):
    def test_builds_consecutive_utc_dates_across_month_boundary(self):
        self.assertEqual(
            [item.isoformat() for item in build_date_range("2026-12-30", 3)],
            ["2026-12-30", "2026-12-31", "2027-01-01"],
        )

    def test_date_range_rejects_invalid_date_and_unsafe_day_count(self):
        for start, days in (("2026-02-30", 2), ("2026-12-20", 1), ("2026-12-20", 8)):
            with self.subTest(start=start, days=days):
                with self.assertRaises(ValueError):
                    build_date_range(start, days)

    def test_daily_assessment_requires_both_streams_and_alignment(self):
        trades = {
            "schema_ok": True, "row_count": 10, "invalid_rows": 0,
            "symbol_mismatches": 0, "timestamp_regressions": 0,
            "clock_alignment_valid": True,
            "clock_alignment": {"ts": {"matched_trades": 10}, "cts": {"matched_trades": 10}},
        }
        book = {
            "schema_observed": True, "message_count": 20, "parse_errors": 0,
            "symbol_mismatches": 0, "missing_fields": 0,
            "timestamp_regressions": 0, "cts_regressions": 0,
            "update_id_regressions": 0, "sequence_regressions": 0,
            "message_types": {"snapshot": 2, "delta": 18},
        }
        self.assertTrue(assess_day(trades, book)["passed"])
        trades["clock_alignment"]["cts"]["matched_trades"] = 0
        self.assertFalse(assess_day(trades, book)["passed"])

    def test_cross_day_ordering_rejects_overlap_or_regression(self):
        days = [
            {"trades_audit": {"first_timestamp": "1798761600", "last_timestamp": "1798847999"},
             "orderbook_audit": {"first_timestamp": 1798761600000, "last_timestamp": 1798847999000,
                                 "first_cts": 1798761600000, "last_cts": 1798847999000}},
            {"trades_audit": {"first_timestamp": "1798848000", "last_timestamp": "1798934399"},
             "orderbook_audit": {"first_timestamp": 1798848000000, "last_timestamp": 1798934399000,
                                 "first_cts": 1798848000000, "last_cts": 1798934399000}},
        ]
        self.assertTrue(assess_cross_day_ordering(days)["passed"])
        days[1]["orderbook_audit"]["first_timestamp"] -= 1000
        self.assertFalse(assess_cross_day_ordering(days)["passed"])

    def test_cross_day_ordering_rejects_boolean_clock_values(self):
        day = {
            "trades_audit": {"first_timestamp": "1798761600", "last_timestamp": "1798847999"},
            "orderbook_audit": {
                "first_timestamp": True, "last_timestamp": 1798847999000,
                "first_cts": 1798761600000, "last_cts": 1798847999000,
            },
        }
        self.assertFalse(assess_cross_day_ordering([day])["passed"])

    def test_cross_day_ordering_fails_closed_when_clock_is_missing(self):
        self.assertFalse(assess_cross_day_ordering([{}])["passed"])


if __name__ == "__main__":
    unittest.main()
