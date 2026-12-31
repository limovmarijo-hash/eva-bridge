"""Offline tests for multi-day BTC trade/book price-presence diagnostics."""
import datetime as dt
import unittest
from unittest.mock import patch

from bybit_btc_multi_day_price_match import (
    aggregate_daily_price_match_days,
    aggregate_price_match_days,
    assess_day,
    unavailable_day_checks,
    run_multi_day_price_match,
)
from bybit_btc_multi_day_archive_audit import assess_cross_day_ordering, build_date_range


def sample_audit():
    return {
        "trade_checks_passed": True,
        "book_checks_passed": True,
        "trade": {
            "first_timestamp": "1797552000.1000",
            "last_timestamp": "1797638399.9000",
            "row_count": 100,
            "invalid_rows": 0,
            "trades_before_first_book": 2,
            "trades_before_snapshot_replacement": 0,
            "trades_with_preceding_book": 98,
            "gzip_crc_checked": True,
            "trade_stream_fully_consumed": True,
            "rpi_value_counts": {"0": 100},
            "by_side": {
                "Buy": {"trades": 50, "price_in_opposite_book": 20,
                        "price_at_best_opposite": 10, "price_at_or_beyond_best_opposite": 30,
                        "no_opposite_book": 0},
                "Sell": {"trades": 48, "price_in_opposite_book": 24,
                         "price_at_best_opposite": 12, "price_at_or_beyond_best_opposite": 36,
                         "no_opposite_book": 0},
            },
        },
        "book": {
            "first_ts": 1797552001283,
            "last_ts": 1797638401285,
            "first_cts": 1797552001181,
            "last_cts": 1797638401181,
            "message_count": 30,
            "snapshot_count": 2,
            "delta_count": 28,
            "book_stream_fully_consumed": True,
            "zip_crc_checked": True,
            "all_snapshot_comparisons_match": True,
            "final_snapshot_matches": True,
        },
    }


class MultiDayPriceMatchTests(unittest.TestCase):
    def test_aggregates_non_reset_snapshot_update_id_gap_diagnostics(self):
        first = {"date_utc": "2026-12-17", "audit": sample_audit()}
        second = {"date_utc": "2026-12-18", "audit": sample_audit()}
        first["audit"]["book"]["snapshot_update_id_gap_events"] = 1
        first["audit"]["book"]["snapshot_update_ids_skipped"] = 38
        second["audit"]["book"]["snapshot_update_id_gap_events"] = 2
        second["audit"]["book"]["snapshot_update_ids_skipped"] = 7

        pooled = aggregate_price_match_days([first, second])
        daily = aggregate_daily_price_match_days([first, second])

        self.assertEqual(pooled["snapshot_update_id_gap_events"], 3)
        self.assertEqual(pooled["snapshot_update_ids_skipped"], 45)
        self.assertEqual(daily[0]["aggregates"]["snapshot_update_id_gap_events"], 1)
        self.assertEqual(daily[0]["aggregates"]["snapshot_update_ids_skipped"], 38)
        self.assertEqual(daily[1]["aggregates"]["snapshot_update_id_gap_events"], 2)
        self.assertEqual(daily[1]["aggregates"]["snapshot_update_ids_skipped"], 7)

    def test_legacy_audits_without_snapshot_gap_fields_default_to_zero(self):
        # Older day-audit artifacts predate the snapshot-gap counters.
        # Aggregation must remain backward compatible and must not invent gaps.
        legacy = {"date_utc": "2026-12-16", "audit": sample_audit()}
        pooled = aggregate_price_match_days([legacy])
        daily = aggregate_daily_price_match_days([legacy])

        self.assertEqual(pooled["snapshot_update_id_gap_events"], 0)
        self.assertEqual(pooled["snapshot_update_ids_skipped"], 0)
        self.assertEqual(daily[0]["aggregates"]["snapshot_update_id_gap_events"], 0)
        self.assertEqual(daily[0]["aggregates"]["snapshot_update_ids_skipped"], 0)

    def test_partial_legacy_snapshot_gap_fields_default_independently(self):
        missing_skipped = {"date_utc": "2026-12-16", "audit": sample_audit()}
        missing_skipped["audit"]["book"]["snapshot_update_id_gap_events"] = 2
        missing_events = {"date_utc": "2026-12-17", "audit": sample_audit()}
        missing_events["audit"]["book"]["snapshot_update_ids_skipped"] = 11

        pooled = aggregate_price_match_days([missing_skipped, missing_events])
        daily = aggregate_daily_price_match_days([missing_skipped, missing_events])

        self.assertEqual(pooled["snapshot_update_id_gap_events"], 2)
        self.assertEqual(pooled["snapshot_update_ids_skipped"], 11)
        self.assertEqual(daily[0]["aggregates"]["snapshot_update_id_gap_events"], 2)
        self.assertEqual(daily[0]["aggregates"]["snapshot_update_ids_skipped"], 0)
        self.assertEqual(daily[1]["aggregates"]["snapshot_update_id_gap_events"], 0)
        self.assertEqual(daily[1]["aggregates"]["snapshot_update_ids_skipped"], 11)

    def test_builds_consecutive_dates(self):
        self.assertEqual(
            [day.isoformat() for day in build_date_range("2026-12-30", 3)],
            ["2026-12-30", "2026-12-31", "2027-01-01"],
        )

    def test_unavailable_day_checks_preserve_schema_and_fail_closed(self):
        result = unavailable_day_checks()
        self.assertIs(result["evidence_assessment_available"], False)
        self.assertEqual(result["failed_evidence_fields"], [])
        self.assertIs(result["passed"], False)
        self.assertIs(result["trade_integrity_passed"], False)
        self.assertIs(result["book_integrity_passed"], False)
        self.assertIs(result["utc_day_bounds_passed"], False)

    @patch("bybit_btc_multi_day_price_match.download_archive", side_effect=OSError("archive unavailable"))
    def test_download_failure_uses_same_unavailable_schema_for_every_day(self, _download):
        report = run_multi_day_price_match("2026-12-18", days=2)

        expected_keys = {
            "trade_integrity_passed",
            "book_integrity_passed",
            "utc_day_bounds_passed",
            "evidence_assessment_available",
            "failed_evidence_fields",
            "passed",
        }
        self.assertEqual(len(report["days"]), 2)
        self.assertFalse(report["all_daily_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")
        for day in report["days"]:
            self.assertEqual(set(day["checks"]), expected_keys)
            self.assertIs(day["checks"]["evidence_assessment_available"], False)
            self.assertEqual(day["checks"]["failed_evidence_fields"], [])
            self.assertIs(day["checks"]["passed"], False)
            self.assertIn("OSError:archive unavailable", day["error"])

    def test_invalid_downloaded_zip_uses_unavailable_schema_and_fails_closed(self):
        def write_invalid_archive(_url, path, _timeout):
            path.write_bytes(b"not-a-valid-zip-archive")
            return {"bytes": path.stat().st_size}

        with patch("bybit_btc_multi_day_price_match.download_archive",
                   side_effect=write_invalid_archive) as download:
            report = run_multi_day_price_match("2026-12-18", days=2)

        expected_keys = {
            "trade_integrity_passed",
            "book_integrity_passed",
            "utc_day_bounds_passed",
            "evidence_assessment_available",
            "failed_evidence_fields",
            "passed",
        }
        self.assertEqual(download.call_count, 4)
        self.assertEqual(len(report["days"]), 2)
        self.assertFalse(report["all_daily_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")
        self.assertFalse(report["cross_day_chronology"]["passed"])
        for day in report["days"]:
            self.assertEqual(set(day["checks"]), expected_keys)
            self.assertIs(day["checks"]["evidence_assessment_available"], False)
            self.assertEqual(day["checks"]["failed_evidence_fields"], [])
            self.assertIs(day["checks"]["passed"], False)
            self.assertTrue(day["error"].startswith("BadZipFile:"))
            self.assertNotIn("audit", day)

    def test_daily_gate_requires_crc_snapshot_and_utc_bounds(self):
        day = dt.date(2026, 12, 18)
        audit = sample_audit()
        self.assertTrue(assess_day(audit, day)["passed"])
        self.assertIs(assess_day(audit, day)["evidence_assessment_available"], True)
        audit["book"]["final_snapshot_matches"] = False
        self.assertFalse(assess_day(audit, day)["passed"])

    def test_daily_gate_rejects_intermediate_snapshot_mismatch_when_final_matches(self):
        day = dt.date(2026, 12, 17)
        audit = sample_audit()
        # This is the observed archive shape: an intermediate snapshot differs,
        # while the later final snapshot matches. The day must remain fail-closed.
        audit["book"]["all_snapshot_comparisons_match"] = False
        audit["book"]["final_snapshot_matches"] = True
        self.assertFalse(assess_day(audit, day)["passed"])

    def test_daily_gate_rejects_snapshot_update_id_gap_even_if_upstream_gate_passes(self):
        day = dt.date(2026, 12, 17)
        audit = sample_audit()
        # Defense in depth: the multi-day gate must not trust a stale or
        # incorrectly permissive upstream summary when raw gap evidence exists.
        audit["book"]["snapshot_update_id_gap_events"] = 1
        audit["book"]["snapshot_update_ids_skipped"] = 38
        audit["book"]["all_snapshot_comparisons_match"] = True
        audit["book"]["final_snapshot_matches"] = True
        audit["book_checks_passed"] = True

        result = assess_day(audit, day)

        self.assertFalse(result["passed"])
        self.assertIs(result["book_integrity_passed"], False)
        self.assertEqual(
            result["failed_evidence_fields"],
            ["book.snapshot_update_id_gap_events"],
        )

    def test_daily_gate_rejects_invalid_snapshot_gap_counter_types(self):
        day = dt.date(2026, 12, 17)
        invalid_values = (False, True, 0.0, "0", -1, None)
        for field in ("snapshot_update_id_gap_events", "snapshot_update_ids_skipped"):
            for invalid_value in invalid_values:
                with self.subTest(field=field, value=invalid_value):
                    audit = sample_audit()
                    audit["book"][field] = invalid_value

                    result = assess_day(audit, day)

                    self.assertFalse(result["passed"])
                    self.assertIs(result["book_integrity_passed"], False)
                    self.assertEqual(
                        result["failed_evidence_fields"],
                        [f"book.{field}"],
                    )

    def test_daily_gate_rejects_skipped_ids_without_a_gap_event(self):
        day = dt.date(2026, 12, 17)
        audit = sample_audit()
        audit["book"]["snapshot_update_ids_skipped"] = 38

        result = assess_day(audit, day)

        self.assertFalse(result["passed"])
        self.assertIs(result["book_integrity_passed"], False)
        self.assertEqual(
            result["failed_evidence_fields"],
            ["book.snapshot_update_ids_skipped"],
        )

    def test_aggregate_reports_invalid_snapshot_gap_counter_types_without_crashing(self):
        audit = sample_audit()
        audit["book"]["snapshot_update_id_gap_events"] = False
        audit["book"]["snapshot_update_ids_skipped"] = "38"

        result = aggregate_price_match_days([{"audit": audit}])

        self.assertEqual(result["snapshot_update_id_gap_events"], 0)
        self.assertEqual(result["snapshot_update_ids_skipped"], 0)
        self.assertEqual(result["invalid_snapshot_gap_counter_values"], 2)

    def test_daily_gate_reports_exact_intermediate_snapshot_evidence_failure(self):
        day = dt.date(2026, 12, 17)
        audit = sample_audit()
        audit["book"]["all_snapshot_comparisons_match"] = False
        audit["book"]["final_snapshot_matches"] = True

        result = assess_day(audit, day)

        self.assertFalse(result["passed"])
        self.assertIs(result["book_integrity_passed"], False)
        self.assertEqual(
            result["failed_evidence_fields"],
            ["book.all_snapshot_comparisons_match"],
        )

    def test_daily_gate_rejects_missing_snapshot_comparison_evidence(self):
        day = dt.date(2026, 12, 17)
        missing_all_comparisons = sample_audit()
        del missing_all_comparisons["book"]["all_snapshot_comparisons_match"]
        self.assertFalse(assess_day(missing_all_comparisons, day)["passed"])

        missing_final_comparison = sample_audit()
        del missing_final_comparison["book"]["final_snapshot_matches"]
        self.assertFalse(assess_day(missing_final_comparison, day)["passed"])

    def test_daily_gate_rejects_trades_before_snapshot_replacement_even_if_upstream_passes(self):
        day = dt.date(2026, 12, 17)
        audit = sample_audit()
        audit["trade"]["trades_before_snapshot_replacement"] = 1
        audit["book_checks_passed"] = True
        result = assess_day(audit, day)
        self.assertFalse(result["passed"])
        self.assertIs(result["book_integrity_passed"], False)
        self.assertIn("trade.trades_before_snapshot_replacement", result["failed_evidence_fields"])

    def test_daily_gate_rejects_invalid_snapshot_replacement_trade_counter(self):
        day = dt.date(2026, 12, 17)
        for value in (True, False, 0.0, "0", -1, None):
            with self.subTest(value=value):
                audit = sample_audit()
                audit["trade"]["trades_before_snapshot_replacement"] = value
                result = assess_day(audit, day)
                self.assertFalse(result["passed"])
                self.assertIn("trade.trades_before_snapshot_replacement", result["failed_evidence_fields"])

    def test_daily_gate_rejects_missing_gzip_or_zip_crc(self):
        day = dt.date(2026, 12, 18)
        audit = sample_audit()
        audit["trade"]["gzip_crc_checked"] = False
        self.assertFalse(assess_day(audit, day)["passed"])
        audit = sample_audit()
        audit["book"]["zip_crc_checked"] = False
        self.assertFalse(assess_day(audit, day)["passed"])

    def test_aggregate_uses_weighted_trade_denominators(self):
        first = {"audit": sample_audit()}
        second_audit = sample_audit()
        second_audit["trade"]["by_side"]["Buy"]["trades"] = 150
        second_audit["trade"]["by_side"]["Buy"]["price_in_opposite_book"] = 30
        second_audit["trade"]["by_side"]["Buy"]["price_at_best_opposite"] = 15
        second_audit["trade"]["by_side"]["Buy"]["price_at_or_beyond_best_opposite"] = 90
        second = {"audit": second_audit}
        result = aggregate_price_match_days([first, second])
        buy = result["by_side"]["Buy"]
        self.assertEqual(buy["trades"], 200)
        self.assertEqual(buy["price_in_opposite_book"], 50)
        self.assertEqual(buy["price_in_opposite_book_pct"], 25.0)
        self.assertEqual(buy["price_at_best_opposite_pct"], 12.5)
        self.assertEqual(buy["price_at_or_beyond_best_opposite_pct"], 60.0)
        self.assertEqual(result["trade_rows"], 200)
        self.assertEqual(result["orderbook_messages"], 60)
        self.assertEqual(result["trades_before_first_book"], 4)
        self.assertEqual(result["rpi_value_counts"], {"0": 200})

    def test_price_match_report_rechecks_cross_day_trade_and_book_chronology(self):
        first = sample_audit()
        second = sample_audit()
        second["trade"]["first_timestamp"] = "1797638400.1000"
        second["trade"]["last_timestamp"] = "1797724799.9000"
        second["book"]["first_ts"] = first["book"]["last_ts"]
        second["book"]["last_ts"] = 1797724801283
        second["book"]["first_cts"] = first["book"]["last_cts"]
        second["book"]["last_cts"] = 1797724801181
        reports = []
        for audit in (first, second):
            reports.append({
                "trades_audit": {
                    "first_timestamp": audit["trade"]["first_timestamp"],
                    "last_timestamp": audit["trade"]["last_timestamp"],
                },
                "orderbook_audit": {
                    "first_timestamp": audit["book"]["first_ts"],
                    "last_timestamp": audit["book"]["last_ts"],
                    "first_cts": audit["book"]["first_cts"],
                    "last_cts": audit["book"]["last_cts"],
                },
            })
        self.assertTrue(assess_cross_day_ordering(reports)["passed"])
        reports[1]["orderbook_audit"]["first_cts"] -= 1
        self.assertFalse(assess_cross_day_ordering(reports)["passed"])

    def test_aggregate_preserves_weighted_quote_age_and_freshness_windows(self):
        audit = sample_audit()
        for side in ("Buy", "Sell"):
            audit["trade"]["by_side"][side].update({
                "quote_age_ms_sum": 150,
                "quote_age_ms_max": 100,
                "freshness": {
                    "10": {"trades": 1, "price_in_opposite_book": 1,
                           "price_at_best_opposite": 0,
                           "price_at_or_beyond_best_opposite": 1},
                    "50": {"trades": 2, "price_in_opposite_book": 1,
                           "price_at_best_opposite": 1,
                           "price_at_or_beyond_best_opposite": 1},
                    "100": {"trades": 3, "price_in_opposite_book": 2,
                            "price_at_best_opposite": 1,
                            "price_at_or_beyond_best_opposite": 2},
                    "250": {"trades": 3, "price_in_opposite_book": 2,
                            "price_at_best_opposite": 1,
                            "price_at_or_beyond_best_opposite": 2},
                    "500": {"trades": 3, "price_in_opposite_book": 2,
                            "price_at_best_opposite": 1,
                            "price_at_or_beyond_best_opposite": 2},
                    "1000": {"trades": 3, "price_in_opposite_book": 2,
                             "price_at_best_opposite": 1,
                             "price_at_or_beyond_best_opposite": 2},
                },
            })
        result = aggregate_price_match_days([{"audit": audit}])
        buy = result["by_side"]["Buy"]
        self.assertEqual(buy["quote_age_ms_avg"], 3.0)
        self.assertEqual(buy["quote_age_ms_max"], 100)
        self.assertEqual(buy["freshness"]["50"]["trades"], 2)
        self.assertEqual(buy["freshness"]["50"]["price_in_opposite_book_pct"], 50.0)

    def test_daily_aggregates_preserve_each_day_without_pooling(self):
        first = sample_audit()
        second = sample_audit()
        first["trade"]["by_side"]["Buy"].update({
            "trades": 10, "quote_age_ms_sum": 20, "quote_age_ms_max": 4,
            "freshness": {"10": {"trades": 8, "price_in_opposite_book": 4,
                                 "price_at_best_opposite": 2,
                                 "price_at_or_beyond_best_opposite": 6}},
        })
        second["trade"]["by_side"]["Buy"].update({
            "trades": 20, "quote_age_ms_sum": 100, "quote_age_ms_max": 9,
            "freshness": {"10": {"trades": 5, "price_in_opposite_book": 1,
                                 "price_at_best_opposite": 1,
                                 "price_at_or_beyond_best_opposite": 2}},
        })
        daily = aggregate_daily_price_match_days([
            {"date_utc": "2026-12-18", "audit": first},
            {"date_utc": "2026-12-19", "audit": second},
        ])
        self.assertEqual([item["date_utc"] for item in daily],
                         ["2026-12-18", "2026-12-19"])
        first_buy = daily[0]["aggregates"]["by_side"]["Buy"]
        second_buy = daily[1]["aggregates"]["by_side"]["Buy"]
        self.assertEqual(first_buy["trades"], 10)
        self.assertEqual(second_buy["trades"], 20)
        self.assertEqual(first_buy["quote_age_ms_avg"], 2.0)
        self.assertEqual(second_buy["quote_age_ms_avg"], 5.0)
        self.assertEqual(first_buy["freshness"]["10"]["price_in_opposite_book_pct"], 50.0)
        self.assertEqual(second_buy["freshness"]["10"]["price_in_opposite_book_pct"], 20.0)

    def test_empty_reports_fail_closed(self):
        result = aggregate_price_match_days([])
        self.assertEqual(result["trade_rows"], 0)
        self.assertIsNone(result["by_side"]["Buy"]["price_in_opposite_book_pct"])


    def test_daily_gate_requires_literal_boolean_integrity_evidence(self):
        day = dt.date(2026, 12, 17)
        evidence_fields = (
            ("audit", "trade_checks_passed"),
            ("trade", "trade_stream_fully_consumed"),
            ("trade", "gzip_crc_checked"),
            ("audit", "book_checks_passed"),
            ("book", "book_stream_fully_consumed"),
            ("book", "zip_crc_checked"),
            ("book", "all_snapshot_comparisons_match"),
            ("book", "final_snapshot_matches"),
        )
        for section, field in evidence_fields:
            for truthy_value in (1, "true"):
                with self.subTest(section=section, field=field, value=truthy_value):
                    audit = sample_audit()
                    target = audit if section == "audit" else audit[section]
                    target[field] = truthy_value
                    self.assertFalse(assess_day(audit, day)["passed"])


if __name__ == "__main__":
    unittest.main()
