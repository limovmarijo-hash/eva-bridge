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
             "orderbook_audit": {"first_timestamp": 1798847999000, "last_timestamp": 1798934399000,
                                 "first_cts": 1798847999000, "last_cts": 1798934399000}},
        ]
        # The public order-book archives repeat one exact event at the UTC boundary.
        self.assertTrue(assess_cross_day_ordering(days)["passed"])
        days[1]["orderbook_audit"]["first_timestamp"] -= 1
        self.assertFalse(assess_cross_day_ordering(days)["passed"])

    def test_cross_day_ordering_rejects_equal_trade_timestamp_at_next_day_start(self):
        days = [
            {"trades_audit": {"first_timestamp": "1798761600", "last_timestamp": "1798848000"},
             "orderbook_audit": {"first_timestamp": 1798761600000, "last_timestamp": 1798848000000,
                                 "first_cts": 1798761600000, "last_cts": 1798848000000}},
            {"trades_audit": {"first_timestamp": "1798848000", "last_timestamp": "1798934399"},
             "orderbook_audit": {"first_timestamp": 1798848000000, "last_timestamp": 1798934399000,
                                 "first_cts": 1798848000000, "last_cts": 1798934399000}},
        ]
        # Unlike order-book archives, trade archives must not repeat a timestamp.
        self.assertFalse(assess_cross_day_ordering(days)["passed"])

    def test_cross_day_ordering_rejects_cts_regression_with_monotonic_transport_ts(self):
        days = [
            {"trades_audit": {"first_timestamp": "1798761600", "last_timestamp": "1798847999"},
             "orderbook_audit": {"first_timestamp": 1798761600000, "last_timestamp": 1798847999000,
                                 "first_cts": 1798761600000, "last_cts": 1798847999000}},
            {"trades_audit": {"first_timestamp": "1798848000", "last_timestamp": "1798934399"},
             "orderbook_audit": {"first_timestamp": 1798847999000, "last_timestamp": 1798934399000,
                                 "first_cts": 1798847998999, "last_cts": 1798934399000}},
        ]
        # Exchange cts is checked independently; monotonic transport ts cannot mask it.
        self.assertFalse(assess_cross_day_ordering(days)["passed"])


    def test_book_boundary_grace_is_limited_to_two_seconds(self):
        import datetime as dt
        from bybit_btc_multi_day_archive_audit import _within_utc_day

        day = dt.date(2026, 12, 18)
        start_ms = int(dt.datetime(2026, 12, 18, tzinfo=dt.timezone.utc).timestamp() * 1000)
        end_ms = start_ms + 86_400_000
        self.assertTrue(_within_utc_day(end_ms + 1_999, day, boundary_grace_ms=2_000))
        self.assertFalse(_within_utc_day(end_ms + 2_000, day, boundary_grace_ms=2_000))
        self.assertFalse(_within_utc_day(True, day, boundary_grace_ms=2_000))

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
