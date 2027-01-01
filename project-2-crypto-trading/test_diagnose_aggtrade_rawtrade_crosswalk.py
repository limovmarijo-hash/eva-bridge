import csv
import hashlib
import io
import tempfile
import unittest
import zipfile
from datetime import date, datetime, time, timezone
from pathlib import Path

from diagnose_aggtrade_rawtrade_crosswalk import (
    AGG_HEADER,
    diagnose_crosswalk,
)
from reconcile_raw_trades_daily_kline import RAW_HEADER


DAY = "2026-12-26"
START_MS = int(datetime.combine(date.fromisoformat(DAY), time.min, tzinfo=timezone.utc).timestamp() * 1000)


def write_zip(directory, name, member_name, rows):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerows(rows)
    archive_path = Path(directory) / name
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(member_name, buffer.getvalue())
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    sidecar = Path(str(archive_path) + ".CHECKSUM")
    sidecar.write_text(f"{digest}  {name}\n", encoding="ascii")
    return archive_path, sidecar


def make_fixture(directory, raw_rows, agg_rows):
    raw_name = f"BTCUSDT-trades-{DAY}.zip"
    agg_name = f"BTCUSDT-aggTrades-{DAY}.zip"
    raw_path, raw_sum = write_zip(
        directory, raw_name, raw_name[:-4] + ".csv", [RAW_HEADER, *raw_rows]
    )
    agg_path, agg_sum = write_zip(
        directory, agg_name, agg_name[:-4] + ".csv", [AGG_HEADER, *agg_rows]
    )
    return raw_path, raw_sum, agg_path, agg_sum


class AggTradeRawTradeCrosswalkTests(unittest.TestCase):
    def setUp(self):
        self.raw_rows = [
            ["10", "100", "1", "100", str(START_MS + 1000), "false"],
            ["11", "100", "2", "200", str(START_MS + 1100), "false"],
            ["12", "101", "3", "303", str(START_MS + 2000), "true"],
            ["13", "100", "4", "400", str(START_MS + 3000), "false"],
        ]
        self.agg_rows = [
            ["5", "100", "3", "10", "11", str(START_MS + 1100), "false"],
            ["6", "101", "3", "12", "12", str(START_MS + 2000), "true"],
        ]

    def diagnose(self, directory, raw_rows=None, agg_rows=None):
        raw_path, raw_sum, agg_path, agg_sum = make_fixture(
            directory,
            self.raw_rows if raw_rows is None else raw_rows,
            self.agg_rows if agg_rows is None else agg_rows,
        )
        return diagnose_crosswalk(
            raw_path, raw_sum, agg_path, agg_sum, day=DAY, symbol="BTCUSDT"
        )

    def test_exact_ranges_and_uncovered_raw_trade_are_reported_without_false_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory)
            self.assertEqual(result["status"], "DIAGNOSTIC_COMPLETE")
            self.assertFalse(result["review_required"])
            self.assertEqual(result["raw_trade_count"], 4)
            self.assertEqual(result["agg_trade_count"], 2)
            self.assertEqual(result["exact_range_match_count"], 2)
            self.assertEqual(result["raw_uncovered_count"], 1)
            self.assertFalse(result["raw_trade_id_range_coverage_complete"])
            self.assertEqual(result["raw_uncovered_after_count"], 1)
            self.assertEqual(result["total_agg_quantity"], "6")
            self.assertEqual(result["total_raw_quantity_inside_agg_ranges"], "6")
            self.assertEqual(result["total_agg_quote_quantity"], "603")
            self.assertEqual(result["total_raw_quote_quantity_inside_agg_ranges"], "603")
            self.assertEqual(result["raw_uncovered_sample"], [{
                "bucket": "after",
                "trade_id": 13,
                "timestamp_ms": START_MS + 3000,
                "price": "100",
                "quantity": "4",
                "quote_quantity": "400",
                "buyer_maker": False,
            }])
            self.assertFalse(result["raw_uncovered_sample_truncated"])

    def test_all_raw_ids_inside_aggregate_ranges_reports_complete_id_range_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(
                directory, raw_rows=self.raw_rows[:3], agg_rows=self.agg_rows,
            )
        self.assertEqual(result["raw_uncovered_count"], 0)
        self.assertTrue(result["raw_trade_id_range_coverage_complete"])

    def test_nonmatching_raw_trade_inside_range_is_reported_not_silently_counted(self):
        agg_rows = [
            ["5", "100", "3", "10", "12", str(START_MS + 2000), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, agg_rows=agg_rows)
            self.assertFalse(result["review_required"])
            self.assertEqual(result["price_side_mismatch_raw_count"], 1)
            self.assertEqual(result["filtered_quantity_match_count"], 1)
            self.assertEqual(result["exact_range_match_count"], 0)

    def test_missing_boundary_endpoint_is_classified_as_boundary(self):
        raw_rows = self.raw_rows[1:3]
        agg_rows = [
            ["5", "100", "3", "10", "11", str(START_MS + 1100), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, raw_rows=raw_rows, agg_rows=agg_rows)
            self.assertFalse(result["review_required"])
            self.assertEqual(result["boundary_range_count"], 1)
            self.assertEqual(result["boundary_partial_range_count"], 1)
            self.assertEqual(result["endpoint_mismatch_count"], 1)
            self.assertEqual(result["internal_endpoint_mismatch_count"], 0)


    def test_internal_missing_endpoint_is_flagged_for_review(self):
        raw_rows = [
            ["10", "100", "1", "100", str(START_MS + 1000), "false"],
            ["12", "100", "2", "200", str(START_MS + 1200), "false"],
        ]
        agg_rows = [
            ["5", "100", "3", "10", "11", str(START_MS + 1200), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, raw_rows=raw_rows, agg_rows=agg_rows)
            self.assertTrue(result["review_required"])
            self.assertEqual(result["internal_endpoint_mismatch_count"], 1)
            self.assertEqual(result["boundary_range_count"], 0)


    def test_empty_internal_aggregate_range_is_flagged_for_review(self):
        raw_rows = [
            ["10", "100", "1", "100", str(START_MS + 1000), "false"],
            ["12", "100", "2", "200", str(START_MS + 1200), "false"],
            ["13", "100", "1", "100", str(START_MS + 1300), "false"],
        ]
        agg_rows = [
            ["5", "100", "1", "11", "11", str(START_MS + 1100), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, raw_rows=raw_rows, agg_rows=agg_rows)
            self.assertTrue(result["review_required"])
            self.assertEqual(result["endpoint_mismatch_count"], 1)
            self.assertEqual(result["internal_endpoint_mismatch_count"], 1)
            self.assertEqual(result["boundary_range_count"], 0)

    def test_overlapping_aggregate_trade_id_ranges_are_flagged(self):
        agg_rows = [
            ["5", "100", "3", "10", "11", str(START_MS + 1100), "false"],
            ["6", "100", "2", "11", "12", str(START_MS + 2000), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, agg_rows=agg_rows)
            self.assertTrue(result["review_required"])
            self.assertGreaterEqual(result["internal_endpoint_mismatch_count"], 1)

    def test_quantity_and_quote_quantity_mismatches_are_reported(self):
        agg_rows = [
            ["5", "100", "4", "10", "11", str(START_MS + 1100), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, agg_rows=agg_rows)
            self.assertTrue(result["review_required"])
            self.assertEqual(result["quantity_mismatch_count"], 1)
            self.assertEqual(result["quote_quantity_mismatch_count"], 1)

    def test_aggregate_timestamp_and_100ms_group_span_are_measured(self):
        raw_rows = [
            ["10", "100", "1", "100", str(START_MS + 1000), "false"],
            ["11", "100", "2", "200", str(START_MS + 1300), "false"],
        ]
        agg_rows = [
            ["5", "100", "3", "10", "11", str(START_MS + 1400), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, raw_rows=raw_rows, agg_rows=agg_rows)
            self.assertEqual(result["max_group_span_ms"], 300)
            self.assertEqual(result["group_span_over_100ms_count"], 1)
            self.assertEqual(result["aggregate_timestamp_delta_min_ms"], 100)

    def test_bad_checksum_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            raw_path, raw_sum, agg_path, agg_sum = make_fixture(
                directory, self.raw_rows, self.agg_rows
            )
            agg_sum.write_text("0" * 64 + "  " + agg_path.name + "\n", encoding="ascii")
            with self.assertRaises(Exception):
                diagnose_crosswalk(
                    raw_path, raw_sum, agg_path, agg_sum, day=DAY, symbol="BTCUSDT"
                )


    def test_leading_uncovered_rows_include_exact_ids_and_market_fields(self):
        raw_rows = [
            ["8", "99", "1", "99", str(START_MS + 800), "true"],
            ["9", "99", "2", "198", str(START_MS + 900), "true"],
            ["10", "100", "1", "100", str(START_MS + 1000), "false"],
            ["11", "100", "2", "200", str(START_MS + 1100), "false"],
        ]
        agg_rows = [
            ["5", "100", "3", "10", "11", str(START_MS + 1100), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, raw_rows=raw_rows, agg_rows=agg_rows)
        self.assertEqual(result["raw_uncovered_before_count"], 2)
        self.assertEqual([row["trade_id"] for row in result["raw_uncovered_sample"]], [8, 9])
        self.assertEqual([row["bucket"] for row in result["raw_uncovered_sample"]], ["before", "before"])
        self.assertEqual(result["raw_uncovered_sample"][0]["price"], "99")
        self.assertEqual(result["raw_uncovered_sample"][0]["buyer_maker"], True)
        self.assertFalse(result["raw_uncovered_sample_truncated"])

    def test_uncovered_sample_is_bounded_and_reports_truncation(self):
        raw_rows = [
            [str(trade_id), "100", "1", "100", str(START_MS + trade_id), "false"]
            for trade_id in range(1, 106)
        ]
        agg_rows = [
            ["5", "100", "1", "105", "105", str(START_MS + 105), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, raw_rows=raw_rows, agg_rows=agg_rows)
        self.assertEqual(result["raw_uncovered_count"], 104)
        self.assertEqual(result["raw_uncovered_sample_limit"], 100)
        self.assertEqual(len(result["raw_uncovered_sample"]), 100)
        self.assertTrue(result["raw_uncovered_sample_truncated"])
        self.assertFalse(result["raw_trade_id_range_coverage_complete"])
        self.assertEqual(result["raw_uncovered_sample"][0]["trade_id"], 1)
        self.assertEqual(result["raw_uncovered_sample"][-1]["trade_id"], 100)

    def test_uncovered_rows_before_between_and_after_ranges_keep_coverage_incomplete(self):
        raw_rows = [
            ["8", "100", "1", "100", str(START_MS + 800), "false"],
            ["10", "100", "1", "100", str(START_MS + 1000), "false"],
            ["11", "100", "1", "100", str(START_MS + 1100), "false"],
            ["12", "100", "1", "100", str(START_MS + 1200), "false"],
            ["14", "100", "1", "100", str(START_MS + 1400), "false"],
        ]
        agg_rows = [
            ["5", "100", "1", "10", "10", str(START_MS + 1000), "false"],
            ["6", "100", "1", "12", "12", str(START_MS + 1200), "false"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = self.diagnose(directory, raw_rows=raw_rows, agg_rows=agg_rows)
        self.assertEqual(result["raw_uncovered_count"], 3)
        self.assertEqual(result["raw_uncovered_before_count"], 1)
        self.assertEqual(result["raw_uncovered_between_count"], 1)
        self.assertEqual(result["raw_uncovered_after_count"], 1)
        self.assertEqual(
            [row["bucket"] for row in result["raw_uncovered_sample"]],
            ["before", "between", "after"],
        )
        self.assertFalse(result["raw_trade_id_range_coverage_complete"])


if __name__ == "__main__":
    unittest.main()
