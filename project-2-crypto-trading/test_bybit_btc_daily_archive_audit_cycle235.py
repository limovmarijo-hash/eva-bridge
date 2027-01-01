"""Cycle 235: strict Bybit standard-book replay and UTC-day coverage checks."""

import datetime as dt
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from decimal import Decimal

import bybit_btc_daily_archive_audit as audit


class BybitArchiveReplayTests(unittest.TestCase):
    def test_snapshot_and_delta_replay_to_a_synchronized_book(self):
        snapshot = {
            "topic": "orderbook.200.BTCUSDT",
            "type": "snapshot",
            "ts": 1000,
            "cts": 999,
            "data": {
                "s": "BTCUSDT", "u": 100, "seq": 500,
                "b": [["100", "1"]], "a": [["101", "1"]],
            },
        }
        delta = {
            "topic": "orderbook.200.BTCUSDT",
            "type": "delta",
            "ts": 1100,
            "cts": 1099,
            "data": {
                "s": "BTCUSDT", "u": 101, "seq": 501,
                "b": [["100", "2"]], "a": [["101", "0"], ["102", "1"]],
            },
        }
        report = audit.audit_orderbook_lines(
            [json.dumps(snapshot), json.dumps(delta)],
            symbol="BTCUSDT",
            collect_clocks=True,
        )
        self.assertEqual(report["book_replay_applied"], 2)
        self.assertEqual(report["book_replay_errors"], 0)
        self.assertTrue(report["book_replay_synced"])
        self.assertEqual(report["book_replay_final"]["best_bid"], ["100.0", "2.0"])
        self.assertEqual(report["book_replay_final"]["best_ask"], ["102.0", "1.0"])
        self.assertEqual(report["book_replay_final"]["bid_levels"], 1)
        self.assertEqual(report["book_replay_final"]["ask_levels"], 1)

    def test_archive_aggregation_preserves_replay_summary(self):
        snapshot = {
            "topic": "orderbook.200.BTCUSDT", "type": "snapshot",
            "ts": 1000, "cts": 999,
            "data": {"s": "BTCUSDT", "u": 100, "seq": 500,
                     "b": [["100", "1"]], "a": [["101", "1"]]},
        }
        delta = {
            "topic": "orderbook.200.BTCUSDT", "type": "delta",
            "ts": 1100, "cts": 1099,
            "data": {"s": "BTCUSDT", "u": 101, "seq": 501,
                     "b": [["100", "2"]], "a": [["101", "0"], ["102", "1"]]},
        }
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "book.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(
                    "book.data",
                    json.dumps(snapshot) + "\\n" + json.dumps(delta) + "\\n",
                )
            report = audit.audit_orderbook_archive(archive_path)
        self.assertEqual(report["book_replay_applied"], 2)
        self.assertEqual(report["book_replay_errors"], 0)
        self.assertTrue(report["book_replay_synced"])
        self.assertIsNone(report["book_replay_first_error"])
        self.assertEqual(report["book_replay_final"]["best_ask"], ["102.0", "1.0"])

    def test_topic_mismatch_is_rejected_by_identity_bound_guard(self):
        snapshot = {
            "topic": "orderbook.50.BTCUSDT",
            "type": "snapshot",
            "ts": 1000,
            "cts": 999,
            "data": {
                "s": "BTCUSDT", "u": 100, "seq": 500,
                "b": [["100", "1"]], "a": [["101", "1"]],
            },
        }
        report = audit.audit_orderbook_lines([json.dumps(snapshot)], symbol="BTCUSDT")
        self.assertEqual(report["book_replay_applied"], 0)
        self.assertEqual(report["book_replay_errors"], 1)
        self.assertFalse(report["book_replay_synced"])
        self.assertIn("mismatched order-book topic", report["book_replay_first_error"]["error"])

    def test_delta_before_snapshot_is_rejected_by_replay_guard(self):
        delta = {
            "topic": "orderbook.200.BTCUSDT",
            "type": "delta",
            "ts": 1000,
            "cts": 999,
            "data": {
                "s": "BTCUSDT", "u": 101, "seq": 501,
                "b": [["100", "1"]], "a": [["101", "1"]],
            },
        }
        report = audit.audit_orderbook_lines([json.dumps(delta)], symbol="BTCUSDT")
        self.assertEqual(report["book_replay_applied"], 0)
        self.assertEqual(report["book_replay_errors"], 1)
        self.assertFalse(report["book_replay_synced"])
        self.assertIn("delta before valid snapshot", report["book_replay_first_error"]["error"])


class BybitArchiveDayCoverageTests(unittest.TestCase):
    def test_actual_sample_endpoint_offsets_fit_declared_tolerances(self):
        day = dt.date(2026, 12, 26)
        start = int(dt.datetime.combine(day, dt.time.min, tzinfo=dt.timezone.utc).timestamp() * 1000)
        end_exclusive = start + 86_400_000
        end = end_exclusive - 1
        trades = {
            "first_timestamp": str(Decimal(start) / Decimal(1000) + Decimal("0.2398")),
            "last_timestamp": str(Decimal(end_exclusive) / Decimal(1000) - Decimal("0.6279")),
        }
        book = {
            "first_timestamp": start + 1284,
            "last_timestamp": end + 1285,
            "first_cts": start + 1281,
            "last_cts": end + 1282,
        }
        coverage = audit.audit_day_coverage("2026-12-26", trades, book)
        self.assertTrue(coverage["trade_coverage_ok"])
        self.assertTrue(coverage["book_ts_coverage_ok"])
        self.assertTrue(coverage["book_cts_coverage_ok"])
        self.assertEqual(coverage["book_start_lag_ms"], 1284)
        self.assertEqual(coverage["book_end_overhang_ms"], 1285)
        self.assertEqual(coverage["trade_start_lag_us"], 239800)
        self.assertEqual(coverage["trade_end_gap_us"], 627899)

    def test_late_or_short_archive_endpoints_fail_coverage(self):
        day = dt.date(2026, 12, 26)
        start = int(dt.datetime.combine(day, dt.time.min, tzinfo=dt.timezone.utc).timestamp() * 1000)
        end_exclusive = start + 86_400_000
        end = end_exclusive - 1
        trades = {
            "first_timestamp": str(Decimal(start) / Decimal(1000) + Decimal("2.0")),
            "last_timestamp": str(Decimal(end_exclusive) / Decimal(1000) - Decimal("2.0")),
        }
        book = {
            "first_timestamp": start + 3000,
            "last_timestamp": end - 3000,
            "first_cts": start + 3000,
            "last_cts": end - 3000,
        }
        coverage = audit.audit_day_coverage("2026-12-26", trades, book)
        self.assertFalse(coverage["trade_coverage_ok"])
        self.assertFalse(coverage["book_ts_coverage_ok"])
        self.assertFalse(coverage["book_cts_coverage_ok"])

    def test_missing_timestamps_fail_closed(self):
        coverage = audit.audit_day_coverage("2026-12-26", {}, {})
        self.assertFalse(coverage["trade_coverage_ok"])
        self.assertFalse(coverage["book_ts_coverage_ok"])
        self.assertFalse(coverage["book_cts_coverage_ok"])


if __name__ == "__main__":
    unittest.main()
