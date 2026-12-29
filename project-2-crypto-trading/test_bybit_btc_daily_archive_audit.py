import gzip
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from bybit_btc_daily_archive_audit import (
    audit_orderbook_archive,
    audit_orderbook_lines,
    audit_trade_archive,
    audit_trade_stream,
)


class BybitBtcArchiveAuditTests(unittest.TestCase):
    def test_trade_stream_counts_side_and_rpi_without_losing_rows(self):
        source = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID,RPI\n"
            "1797724800.001,BTCUSDT,Buy,0.01,90000.0,id-1,false\n"
            "1797724800.002,BTCUSDT,Sell,0.02,90001.0,id-2,true\n"
        )
        report = audit_trade_stream(source)
        self.assertTrue(report["schema_ok"])
        self.assertEqual(report["row_count"], 2)
        self.assertEqual(report["taker_side_counts"], {"Buy": 1, "Sell": 1})
        self.assertEqual(report["rpi_value_counts"], {"false": 1, "true": 1})
        self.assertEqual(report["timestamp_regressions"], 0)

    def test_trade_stream_flags_invalid_rows(self):
        source = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\\n"
            "1797724800.002,BTCUSDT,Buy,0.01,90000.0,id-1\\n"
            "1797724800.003,BTCUSDT,Hold,0.02,90001.0,id-2\\n"
        )
        report = audit_trade_stream(source)
        self.assertEqual(report["row_count"], 2)
        self.assertEqual(report["invalid_rows"], 1)

    def test_trade_stream_detects_valid_timestamp_regression(self):
        source = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\\n"
            "1797724800.002,BTCUSDT,Buy,0.01,90000.0,id-1\\n"
            "1797724800.001,BTCUSDT,Sell,0.02,90001.0,id-2\\n"
        )
        report = audit_trade_stream(source)
        self.assertEqual(report["invalid_rows"], 0)
        self.assertEqual(report["timestamp_regressions"], 1)

    def test_trade_archive_streams_to_eof_and_checks_gzip_crc(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trades.csv.gz"
            with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                stream.write(
                    "timestamp,symbol,side,size,price,trdMatchID\n"
                    "1797724800.001,BTCUSDT,Buy,0.01,90000.0,id-1\n"
                )
            report = audit_trade_archive(path)
            self.assertTrue(report["gzip_crc_checked"])
            self.assertEqual(report["row_count"], 1)
            self.assertEqual(report["invalid_rows"], 0)

    def test_orderbook_stream_counts_snapshots_and_deltas(self):
        messages = [
            {"topic": "orderbook.200.BTCUSDT", "type": "snapshot", "ts": 1000,
             "data": {"s": "BTCUSDT", "b": [["90000", "1"]], "a": [["90001", "2"]], "u": 1, "seq": 10}},
            {"topic": "orderbook.200.BTCUSDT", "type": "delta", "ts": 1100,
             "data": {"s": "BTCUSDT", "b": [["90000", "2"]], "a": [], "u": 2, "seq": 11}},
        ]
        lines = [json.dumps(item) for item in messages]
        report = audit_orderbook_lines(lines)
        self.assertEqual(report["message_count"], 2)
        self.assertEqual(report["message_types"], {"snapshot": 1, "delta": 1})
        self.assertEqual(report["parse_errors"], 0)
        self.assertEqual(report["missing_fields"], 0)
        self.assertEqual(report["timestamp_regressions"], 0)

    def test_orderbook_snapshot_reset_is_not_misclassified_as_regression(self):
        messages = [
            {"type": "snapshot", "ts": 1000, "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 1, "seq": 10}},
            {"type": "delta", "ts": 1100, "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 5, "seq": 11}},
            {"type": "snapshot", "ts": 1200, "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 1, "seq": 12}},
        ]
        report = audit_orderbook_lines([json.dumps(item) for item in messages])
        self.assertEqual(report["reset_snapshots"], 1)
        self.assertEqual(report["update_id_regressions"], 0)
        self.assertEqual(report["sequence_regressions"], 0)

    def test_orderbook_archive_reads_member_to_eof_for_zip_crc(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "book.data.zip"
            message = {
                "type": "snapshot", "ts": 1000,
                "data": {"s": "BTCUSDT", "b": [["90000", "1"]], "a": [["90001", "2"]], "u": 1, "seq": 10},
            }
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("book.data", json.dumps(message) + "\n")
            report = audit_orderbook_archive(path)
            self.assertTrue(report["zip_crc_checked"])
            self.assertEqual(report["member_count"], 1)
            self.assertEqual(report["message_count"], 1)
            self.assertTrue(report["schema_observed"])

    def test_orderbook_stream_records_malformed_lines_and_symbol_mismatch(self):
        lines = [
            "{not-json",
            json.dumps({"type": "snapshot", "ts": 1000,
                        "data": {"s": "SOLUSDT", "b": [], "a": [], "u": 1, "seq": 1}}),
        ]
        report = audit_orderbook_lines(lines)
        self.assertEqual(report["parse_errors"], 1)
        self.assertEqual(report["symbol_mismatches"], 1)


if __name__ == "__main__":
    unittest.main()
