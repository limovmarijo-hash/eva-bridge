import gzip
import io
import json
import tempfile
import unittest
import zipfile
from array import array
from pathlib import Path
from unittest import mock

import bybit_btc_daily_archive_audit as archive_audit

from bybit_btc_daily_archive_audit import (
    archive_urls,
    audit_orderbook_archive,
    audit_orderbook_lines,
    audit_trade_archive,
    audit_trade_event_context,
    audit_orderbook_event_context,
    audit_max_age_event_contexts,
    audit_trade_stream,
)


class BybitBtcArchiveAuditTests(unittest.TestCase):
    def test_archive_urls_select_requested_utc_day(self):
        trade_url, book_url = archive_urls("2026-12-15")
        self.assertEqual(
            trade_url,
            "https://public.bybit.com/trading/BTCUSDT/BTCUSDT2026-12-15.csv.gz",
        )
        self.assertEqual(
            book_url,
            "https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/2026-12-15_BTCUSDT_ob200.data.zip",
        )
        self.assertEqual(archive_urls("2026-12-17")[0].split("/")[-1], "BTCUSDT2026-12-17.csv.gz")

    def test_archive_urls_reject_non_iso_or_invalid_dates(self):
        for value in ("2026-2-15", "2026-02-30", "../2026-12-15", ""):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "archive_date_must_be_iso_utc_date"):
                    archive_urls(value)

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
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1797724800.002,BTCUSDT,Buy,0.01,90000.0,id-1\n"
            "1797724800.003,BTCUSDT,Hold,0.02,90001.0,id-2\n"
        )
        report = audit_trade_stream(source)
        self.assertEqual(report["row_count"], 2)
        self.assertEqual(report["invalid_rows"], 1)

    def test_trade_stream_detects_valid_timestamp_regression(self):
        source = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1797724800.002,BTCUSDT,Buy,0.01,90000.0,id-1\n"
            "1797724800.001,BTCUSDT,Sell,0.02,90001.0,id-2\n"
        )
        report = audit_trade_stream(
            source,
            book_ts_values=array("Q", [1797724800000]),
            book_cts_values=array("Q", [1797724799990]),
        )
        self.assertEqual(report["invalid_rows"], 0)
        self.assertEqual(report["timestamp_regressions"], 1)
        self.assertFalse(report["clock_alignment_valid"])

    def test_trade_stream_aligns_to_ts_and_cts_with_preceding_message(self):
        source = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.01,90000.0,id-1\n"
        )
        report = audit_trade_stream(
            source,
            book_ts_values=array("Q", [1000, 1100]),
            book_cts_values=array("Q", [990, 1090]),
        )
        self.assertTrue(report["clock_alignment_valid"])
        self.assertEqual(report["clock_alignment"]["ts"]["matched_trades"], 1)
        self.assertEqual(report["clock_alignment"]["ts"]["p50_preceding_message_age_ms"], 50)
        self.assertEqual(report["clock_alignment"]["cts"]["p50_preceding_message_age_ms"], 60)

    def test_clock_alignment_records_trade_and_preceding_book_for_max_age(self):
        source = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.01,90000.0,id-1\n"
            "1.250,BTCUSDT,Sell,0.02,90001.0,id-2\n"
        )
        report = audit_trade_stream(
            source,
            book_ts_values=array("Q", [1000, 1100]),
            book_cts_values=array("Q", [990, 1090]),
        )

        ts = report["clock_alignment"]["ts"]
        cts = report["clock_alignment"]["cts"]
        self.assertEqual(ts["max_preceding_message_age_ms"], 150)
        self.assertEqual(ts["max_age_trade_timestamp_ms"], 1250)
        self.assertEqual(ts["max_age_preceding_book_timestamp_ms"], 1100)
        self.assertEqual(ts["max_age_trade_match_id"], "id-2")
        self.assertEqual(cts["max_preceding_message_age_ms"], 160)
        self.assertEqual(cts["max_age_trade_timestamp_ms"], 1250)
        self.assertEqual(cts["max_age_preceding_book_timestamp_ms"], 1090)
        self.assertEqual(cts["max_age_trade_match_id"], "id-2")


    def test_clock_alignment_records_event_when_maximum_age_is_zero(self):
        source = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.000,BTCUSDT,Buy,0.01,90000.0,id-exact\n"
        )
        report = audit_trade_stream(
            source,
            book_ts_values=array("Q", [1000]),
            book_cts_values=array("Q", [1000]),
        )

        for clock in ("ts", "cts"):
            with self.subTest(clock=clock):
                result = report["clock_alignment"][clock]
                self.assertEqual(result["max_preceding_message_age_ms"], 0)
                self.assertEqual(result["max_age_trade_timestamp_ms"], 1000)
                self.assertEqual(result["max_age_preceding_book_timestamp_ms"], 1000)
                self.assertEqual(result["max_age_trade_match_id"], "id-exact")


    def test_foreign_or_unidentified_trades_do_not_contaminate_btc_clocks(self):
        for foreign_symbol in ("ETHUSDT", ""):
            with self.subTest(foreign_symbol=foreign_symbol):
                rows = [
                    "timestamp,symbol,side,size,price,trdMatchID,RPI",
                    "1.050,BTCUSDT,Buy,0.01,90000.0,id-btc-1,true",
                    f"9.999,{foreign_symbol},Sell,0.02,90001.0,id-foreign,false",
                    "1.150,BTCUSDT,Sell,0.03,89999.0,id-btc-2,false",
                ]
                source = io.StringIO("\n".join(rows) + "\n")
                report = audit_trade_stream(
                    source,
                    book_ts_values=array("Q", [1000, 1100, 9000]),
                    book_cts_values=array("Q", [990, 1090, 8990]),
                )

                self.assertEqual(report["row_count"], 3)
                self.assertEqual(report["invalid_rows"], 0)
                self.assertEqual(report["symbol_mismatches"], 1)
                self.assertEqual(report["timestamp_regressions"], 0)
                self.assertEqual(report["first_timestamp"], "1.050")
                self.assertEqual(report["last_timestamp"], "1.150")
                self.assertEqual(report["taker_side_counts"], {"Buy": 1, "Sell": 1})
                self.assertEqual(report["rpi_value_counts"], {"true": 1, "false": 1})
                self.assertEqual(report["clock_alignment"]["ts"]["matched_trades"], 2)
                self.assertEqual(report["clock_alignment"]["cts"]["matched_trades"], 2)
                self.assertEqual(
                    report["clock_alignment"]["ts"]["p50_preceding_message_age_ms"], 50
                )
                self.assertEqual(
                    report["clock_alignment"]["cts"]["p50_preceding_message_age_ms"], 60
                )
                self.assertTrue(report["clock_alignment_valid"])

    def test_trade_event_context_returns_bounded_exact_match_neighbors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trades.csv.gz"
            with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                stream.write(
                    "timestamp,symbol,side,size,price,trdMatchID\n"
                    "1.000,BTCUSDT,Buy,0.01,90000,id-1\n"
                    "1.001,BTCUSDT,Sell,0.02,90001,id-2\n"
                    "1.002,BTCUSDT,Buy,0.03,90002,target\n"
                    "1.003,BTCUSDT,Sell,0.04,90003,id-4\n"
                    "1.004,ETHUSDT,Buy,1,100,id-foreign\n"
                    "1.005,BTCUSDT,Buy,0.05,90005,id-5\n"
                )
            context = audit_trade_event_context(path, "target", before=2, after=2)
            self.assertEqual(context["target_trade"]["trdMatchID"], "target")
            self.assertEqual([x["trdMatchID"] for x in context["preceding_trades"]], ["id-1", "id-2"])
            self.assertEqual([x["trdMatchID"] for x in context["following_trades"]], ["id-4", "id-5"])

    def test_max_age_contexts_use_independent_ts_and_cts_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            trade_path = Path(directory) / "trades.csv.gz"
            book_path = Path(directory) / "book.data.zip"
            with gzip.open(trade_path, "wt", encoding="utf-8", newline="") as stream:
                stream.write(
                    "timestamp,symbol,side,size,price,trdMatchID\n"
                    "1.000,BTCUSDT,Buy,0.01,90000,id-before\n"
                    "1.002,BTCUSDT,Buy,0.02,90001,target-ts\n"
                    "1.003,BTCUSDT,Sell,0.03,90002,target-cts\n"
                    "1.004,BTCUSDT,Buy,0.04,90003,id-after\n"
                )
            messages = [
                {"type": "snapshot", "ts": 1000, "cts": 990,
                 "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 1, "seq": 10}},
                {"type": "delta", "ts": 1001, "cts": 991,
                 "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 2, "seq": 11}},
                {"type": "delta", "ts": 1002, "cts": 992,
                 "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 3, "seq": 12}},
                {"type": "delta", "ts": 1003, "cts": 993,
                 "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 4, "seq": 13}},
            ]
            with zipfile.ZipFile(book_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("book.data", "".join(json.dumps(item) + "\n" for item in messages))

            contexts = audit_max_age_event_contexts(
                trade_path,
                book_path,
                {
                    "ts": {
                        "max_age_trade_timestamp_ms": 1002,
                        "max_age_trade_match_id": "target-ts",
                    },
                    "cts": {
                        "max_age_trade_timestamp_ms": 1003,
                        "max_age_trade_match_id": "target-cts",
                    },
                },
            )

            self.assertEqual(contexts["ts"]["trade_neighbors"]["target_trade"]["trdMatchID"], "target-ts")
            self.assertEqual(contexts["cts"]["trade_neighbors"]["target_trade"]["trdMatchID"], "target-cts")
            self.assertEqual(contexts["ts"]["max_age_trade_timestamp_ms"], 1002)
            self.assertEqual(contexts["cts"]["max_age_trade_timestamp_ms"], 1003)
            self.assertEqual(contexts["ts"]["book_neighbors"]["ts"]["target_trade_timestamp_ms"], 1002)
            self.assertEqual(contexts["cts"]["book_neighbors"]["ts"]["target_trade_timestamp_ms"], 1003)

    def test_orderbook_event_context_returns_neighbors_on_both_clocks(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "book.data.zip"
            messages = [
                {"type": "snapshot", "ts": 1000, "cts": 990,
                 "data": {"s": "BTCUSDT", "b": [["100", "1"]], "a": [["101", "1"]], "u": 1, "seq": 10}},
                {"type": "delta", "ts": 1100, "cts": 1090,
                 "data": {"s": "BTCUSDT", "b": [["100", "2"]], "a": [], "u": 2, "seq": 11}},
                {"type": "delta", "ts": 1200, "cts": 1190,
                 "data": {"s": "BTCUSDT", "b": [], "a": [["101", "2"]], "u": 3, "seq": 12}},
            ]
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("book.data", "".join(json.dumps(x) + "\n" for x in messages))
            context = audit_orderbook_event_context(path, 1100, before=2, after=2)
            self.assertEqual(
                [x["ts_ms"] for x in context["ts"]["events_before_or_at_trade"]],
                [1000, 1100],
            )
            self.assertEqual(
                [x["ts_ms"] for x in context["ts"]["events_after_trade"]],
                [1200],
            )
            self.assertEqual(
                [x["cts_ms"] for x in context["cts"]["events_before_or_at_trade"]],
                [990, 1090],
            )
            self.assertEqual(
                [x["cts_ms"] for x in context["cts"]["events_after_trade"]],
                [1190],
            )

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

    def test_orderbook_stream_separates_snapshot_depth_from_delta_payload(self):
        messages = [
            {"topic": "orderbook.200.BTCUSDT", "type": "snapshot", "ts": 1000, "cts": 995,
             "data": {"s": "BTCUSDT", "b": [["90000", "1"]], "a": [["90001", "2"]], "u": 1, "seq": 10}},
            {"topic": "orderbook.200.BTCUSDT", "type": "delta", "ts": 1100, "cts": 1095,
             "data": {"s": "BTCUSDT", "b": [["90000", "2"], ["89999", "1"]], "a": [], "u": 2, "seq": 11}},
        ]
        report = audit_orderbook_lines(
            [json.dumps(item) for item in messages], collect_clocks=True
        )
        self.assertEqual(report["message_count"], 2)
        self.assertEqual(report["message_types"], {"snapshot": 1, "delta": 1})
        self.assertEqual(report["missing_fields"], 0)
        self.assertEqual(report["timestamp_regressions"], 0)
        self.assertEqual(report["cts_regressions"], 0)
        self.assertEqual(report["max_snapshot_bid_entries"], 1)
        self.assertEqual(report["max_delta_bid_entries"], 2)
        self.assertEqual(list(report["_clock_cts_values"]), [995, 1095])

    def test_orderbook_snapshot_reset_is_not_misclassified_as_regression(self):
        messages = [
            {"type": "snapshot", "ts": 1000, "cts": 995,
             "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 1, "seq": 10}},
            {"type": "delta", "ts": 1100, "cts": 1095,
             "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 5, "seq": 11}},
            {"type": "snapshot", "ts": 1200, "cts": 1195,
             "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 1, "seq": 12}},
        ]
        report = audit_orderbook_lines([json.dumps(item) for item in messages])
        self.assertEqual(report["reset_snapshots"], 1)
        self.assertEqual(report["update_id_regressions"], 0)
        self.assertEqual(report["sequence_regressions"], 0)

    def test_orderbook_archive_reads_member_to_eof_for_zip_crc(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "book.data.zip"
            message = {
                "type": "snapshot", "ts": 1000, "cts": 995,
                "data": {"s": "BTCUSDT", "b": [["90000", "1"]], "a": [["90001", "2"]], "u": 1, "seq": 10},
            }
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("book.data", json.dumps(message) + "\n")
            report = audit_orderbook_archive(path)
            self.assertTrue(report["zip_crc_checked"])
            self.assertEqual(report["member_count"], 1)
            self.assertEqual(report["message_count"], 1)
            self.assertEqual(list(report["_clock_ts_values"]), [1000])
            self.assertTrue(report["schema_observed"])

    def test_orderbook_stream_records_malformed_lines_and_symbol_mismatch(self):
        lines = [
            "{not-json",
            json.dumps({"type": "snapshot", "ts": 1000, "cts": 995,
                        "data": {"s": "SOLUSDT", "b": [], "a": [], "u": 1, "seq": 1}}),
        ]
        report = audit_orderbook_lines(lines)
        self.assertEqual(report["parse_errors"], 1)
        self.assertEqual(report["symbol_mismatches"], 1)

    def test_foreign_or_missing_symbol_events_do_not_contaminate_btc_clocks(self):
        for symbol_state in ("foreign", "missing"):
            with self.subTest(symbol_state=symbol_state):
                messages = [
                    {"type": "snapshot", "ts": 1000, "cts": 995,
                     "data": {"s": "BTCUSDT", "b": [["100", "1"]],
                              "a": [["101", "1"]], "u": 1, "seq": 10}},
                    {"type": "delta", "ts": 9000, "cts": 8995,
                     "data": {"s": "ETHUSDT", "b": [["99", "50"], ["98", "40"]],
                              "a": [["102", "30"]], "u": 90, "seq": 900}},
                    {"type": "delta", "ts": 1100, "cts": 1095,
                     "data": {"s": "BTCUSDT", "b": [["100", "2"]],
                              "a": [], "u": 2, "seq": 11}},
                    {"type": "snapshot", "ts": 1200, "cts": 1195,
                     "data": {"s": "BTCUSDT", "b": [["100", "2"]],
                              "a": [["101", "1"]], "u": 3, "seq": 12}},
                ]
                if symbol_state == "missing":
                    del messages[1]["data"]["s"]

                report = audit_orderbook_lines(
                    [json.dumps(item) for item in messages], collect_clocks=True
                )

                self.assertEqual(report["message_count"], 4)
                self.assertEqual(report["message_types"], {"snapshot": 2, "delta": 2})
                self.assertEqual(report["symbol_mismatches"], int(symbol_state == "foreign"))
                self.assertEqual(report["missing_fields"], int(symbol_state == "missing"))
                self.assertEqual(report["timestamp_regressions"], 0)
                self.assertEqual(report["cts_regressions"], 0)
                self.assertEqual(report["first_timestamp"], 1000)
                self.assertEqual(report["last_timestamp"], 1200)
                self.assertEqual(report["first_cts"], 995)
                self.assertEqual(report["last_cts"], 1195)
                self.assertEqual(list(report["_clock_ts_values"]), [1000, 1100, 1200])
                self.assertEqual(list(report["_clock_cts_values"]), [995, 1095, 1195])
                self.assertEqual(report["max_delta_bid_entries"], 1)
                self.assertEqual(report["max_delta_ask_entries"], 0)

    def test_unknown_message_type_does_not_contaminate_btc_clocks_or_depth(self):
        messages = [
            {"type": "snapshot", "ts": 1000, "cts": 995,
             "data": {"s": "BTCUSDT", "b": [["100", "1"]],
                      "a": [["101", "1"]], "u": 1, "seq": 10}},
            {"type": "trade", "ts": 9000, "cts": 8995,
             "data": {"s": "BTCUSDT", "b": [["99", "50"], ["98", "40"]],
                      "a": [["102", "30"], ["103", "20"]], "u": 90, "seq": 900}},
            {"type": "delta", "ts": 1100, "cts": 1095,
             "data": {"s": "BTCUSDT", "b": [["100", "2"]], "a": [],
                      "u": 2, "seq": 11}},
            {"type": "snapshot", "ts": 1200, "cts": 1195,
             "data": {"s": "BTCUSDT", "b": [["100", "2"]],
                      "a": [["101", "1"]], "u": 3, "seq": 12}},
        ]
        report = audit_orderbook_lines(
            [json.dumps(item) for item in messages], collect_clocks=True
        )

        self.assertEqual(report["message_count"], 4)
        self.assertEqual(report["message_types"], {"snapshot": 2, "trade": 1, "delta": 1})
        self.assertEqual(report["missing_fields"], 1)
        self.assertEqual(report["timestamp_regressions"], 0)
        self.assertEqual(report["cts_regressions"], 0)
        self.assertEqual(report["first_timestamp"], 1000)
        self.assertEqual(report["last_timestamp"], 1200)
        self.assertEqual(report["first_cts"], 995)
        self.assertEqual(report["last_cts"], 1195)
        self.assertEqual(list(report["_clock_ts_values"]), [1000, 1100, 1200])
        self.assertEqual(list(report["_clock_cts_values"]), [995, 1095, 1195])
        self.assertEqual(report["max_bid_entries_per_message"], 1)
        self.assertEqual(report["max_ask_entries_per_message"], 1)
        self.assertEqual(report["max_delta_bid_entries"], 1)
        self.assertEqual(report["max_delta_ask_entries"], 0)

    def test_invalid_book_event_fields_are_rejected_atomically(self):
        invalid_fields = (
            ("ts", True, "message"),
            ("cts", 1200.5, "message"),
            ("u", "4", "data"),
            ("seq", False, "data"),
            ("b", None, "data"),
            ("a", "not-a-list", "data"),
        )
        for field, invalid_value, section in invalid_fields:
            with self.subTest(field=field, value=invalid_value):
                messages = [
                    {"type": "snapshot", "ts": 1000, "cts": 995,
                     "data": {"s": "BTCUSDT", "b": [["100", "1"]],
                              "a": [["101", "1"]], "u": 1, "seq": 10}},
                    {"type": "delta", "ts": 9000, "cts": 8995,
                     "data": {"s": "BTCUSDT", "b": [["99", "50"], ["98", "40"]],
                              "a": [["102", "30"], ["103", "20"]], "u": 90, "seq": 900}},
                    {"type": "delta", "ts": 1100, "cts": 1095,
                     "data": {"s": "BTCUSDT", "b": [["100", "2"]], "a": [],
                              "u": 2, "seq": 11}},
                    {"type": "snapshot", "ts": 1200, "cts": 1195,
                     "data": {"s": "BTCUSDT", "b": [["100", "2"]],
                              "a": [["101", "1"]], "u": 3, "seq": 12}},
                ]
                target = messages[1] if section == "message" else messages[1]["data"]
                target[field] = invalid_value

                report = audit_orderbook_lines(
                    [json.dumps(item) for item in messages], collect_clocks=True
                )

                self.assertEqual(report["message_count"], 4)
                self.assertEqual(report["missing_fields"], 1)
                self.assertEqual(report["timestamp_regressions"], 0)
                self.assertEqual(report["cts_regressions"], 0)
                self.assertEqual(report["update_id_regressions"], 0)
                self.assertEqual(report["sequence_regressions"], 0)
                self.assertEqual(report["first_timestamp"], 1000)
                self.assertEqual(report["last_timestamp"], 1200)
                self.assertEqual(report["first_cts"], 995)
                self.assertEqual(report["last_cts"], 1195)
                self.assertEqual(list(report["_clock_ts_values"]), [1000, 1100, 1200])
                self.assertEqual(list(report["_clock_cts_values"]), [995, 1095, 1195])
                self.assertEqual(report["max_bid_entries_per_message"], 1)
                self.assertEqual(report["max_ask_entries_per_message"], 1)
                self.assertEqual(report["max_delta_bid_entries"], 1)
                self.assertEqual(report["max_delta_ask_entries"], 0)

    def test_orderbook_detects_cts_regression(self):
        messages = [
            {"type": "snapshot", "ts": 1000, "cts": 995,
             "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 1, "seq": 10}},
            {"type": "delta", "ts": 1100, "cts": 990,
             "data": {"s": "BTCUSDT", "b": [], "a": [], "u": 2, "seq": 11}},
        ]
        report = audit_orderbook_lines([json.dumps(item) for item in messages])
        self.assertEqual(report["cts_regressions"], 1)

    def test_max_age_contexts_reuse_identical_clock_targets(self):
        target = {
            "max_age_trade_timestamp_ms": 1002,
            "max_age_trade_match_id": "same-target",
        }
        with (
            mock.patch.object(
                archive_audit,
                "audit_trade_event_context",
                return_value={"target_trade": {"trdMatchID": "same-target"}},
            ) as trade_context,
            mock.patch.object(
                archive_audit,
                "audit_orderbook_event_context",
                return_value={
                    "ts": {"target_trade_timestamp_ms": 1002},
                    "cts": {"target_trade_timestamp_ms": 992},
                },
            ) as book_context,
        ):
            contexts = audit_max_age_event_contexts(
                Path("unused-trades"),
                Path("unused-book"),
                {"ts": target, "cts": dict(target)},
            )

        self.assertEqual(trade_context.call_count, 1)
        self.assertEqual(book_context.call_count, 1)
        self.assertEqual(contexts["ts"], contexts["cts"])
        self.assertEqual(set(contexts["ts"]["book_neighbors"]), {"ts", "cts"})

    def test_max_age_contexts_do_not_fallback_to_an_incomplete_clock(self):
        with (
            mock.patch.object(
                archive_audit,
                "audit_trade_event_context",
                return_value={"target_trade": {"trdMatchID": "ts-only"}},
            ) as trade_context,
            mock.patch.object(
                archive_audit,
                "audit_orderbook_event_context",
                return_value={"ts": {"target_trade_timestamp_ms": 1002}},
            ) as book_context,
        ):
            contexts = audit_max_age_event_contexts(
                Path("unused-trades"),
                Path("unused-book"),
                {
                    "ts": {
                        "max_age_trade_timestamp_ms": 1002,
                        "max_age_trade_match_id": "ts-only",
                    },
                    "cts": {
                        "max_age_trade_timestamp_ms": 1003,
                        "max_age_trade_match_id": "",
                    },
                },
            )

        self.assertEqual(set(contexts), {"ts"})
        self.assertEqual(contexts["ts"]["max_age_trade_match_id"], "ts-only")
        self.assertEqual(trade_context.call_count, 1)
        self.assertEqual(book_context.call_count, 1)


    def test_max_age_context_cache_key_requires_both_timestamp_and_match_id(self):
        scenarios = (
            {
                "ts": {
                    "max_age_trade_timestamp_ms": 1002,
                    "max_age_trade_match_id": "match-a",
                },
                "cts": {
                    "max_age_trade_timestamp_ms": 1002,
                    "max_age_trade_match_id": "match-b",
                },
            },
            {
                "ts": {
                    "max_age_trade_timestamp_ms": 1002,
                    "max_age_trade_match_id": "same-match",
                },
                "cts": {
                    "max_age_trade_timestamp_ms": 1003,
                    "max_age_trade_match_id": "same-match",
                },
            },
        )

        for alignment in scenarios:
            with self.subTest(alignment=alignment):
                with (
                    mock.patch.object(
                        archive_audit,
                        "audit_trade_event_context",
                        side_effect=lambda path, match_id: {
                            "target_trade": {"trdMatchID": match_id}
                        },
                    ) as trade_context,
                    mock.patch.object(
                        archive_audit,
                        "audit_orderbook_event_context",
                        side_effect=lambda path, timestamp: {
                            "ts": {"target_trade_timestamp_ms": timestamp}
                        },
                    ) as book_context,
                ):
                    contexts = audit_max_age_event_contexts(
                        Path("unused-trades"),
                        Path("unused-book"),
                        alignment,
                    )

                self.assertEqual(set(contexts), {"ts", "cts"})
                self.assertEqual(trade_context.call_count, 2)
                self.assertEqual(book_context.call_count, 2)
                self.assertEqual(
                    contexts["ts"]["trade_neighbors"]["target_trade"]["trdMatchID"],
                    alignment["ts"]["max_age_trade_match_id"],
                )
                self.assertEqual(
                    contexts["cts"]["trade_neighbors"]["target_trade"]["trdMatchID"],
                    alignment["cts"]["max_age_trade_match_id"],
                )
                self.assertEqual(
                    contexts["ts"]["book_neighbors"]["ts"]["target_trade_timestamp_ms"],
                    alignment["ts"]["max_age_trade_timestamp_ms"],
                )
                self.assertEqual(
                    contexts["cts"]["book_neighbors"]["ts"]["target_trade_timestamp_ms"],
                    alignment["cts"]["max_age_trade_timestamp_ms"],
                )


    def test_orderbook_rejects_malformed_price_size_levels_atomically(self):
        invalid_levels = (
            ["100", "1", "extra"],
            ["100"],
            "not-a-level",
            [None, "1"],
            ["NaN", "1"],
            ["100", "-1"],
            ["0", "1"],
        )
        for invalid_level in invalid_levels:
            with self.subTest(invalid_level=invalid_level):
                messages = [
                    {"type": "snapshot", "ts": 1000, "cts": 995,
                     "data": {"s": "BTCUSDT", "b": [["100", "1"]],
                              "a": [["101", "1"]], "u": 1, "seq": 10}},
                    {"type": "delta", "ts": 9000, "cts": 8995,
                     "data": {"s": "BTCUSDT", "b": [invalid_level], "a": [],
                              "u": 90, "seq": 900}},
                    {"type": "delta", "ts": 1100, "cts": 1095,
                     "data": {"s": "BTCUSDT", "b": [["100", "2"]], "a": [],
                              "u": 2, "seq": 11}},
                ]
                report = audit_orderbook_lines(
                    [json.dumps(item) for item in messages], collect_clocks=True
                )
                self.assertEqual(report["missing_fields"], 1)
                self.assertEqual(report["timestamp_regressions"], 0)
                self.assertEqual(report["cts_regressions"], 0)
                self.assertEqual(report["update_id_regressions"], 0)
                self.assertEqual(report["sequence_regressions"], 0)
                self.assertEqual(list(report["_clock_ts_values"]), [1000, 1100])
                self.assertEqual(list(report["_clock_cts_values"]), [995, 1095])
                self.assertEqual(report["max_delta_bid_entries"], 1)

    def test_zero_size_delta_level_remains_valid(self):
        message = {
            "type": "delta", "ts": 1100, "cts": 1095,
            "data": {"s": "BTCUSDT", "b": [["100", "0"]], "a": [],
                     "u": 2, "seq": 11},
        }
        report = audit_orderbook_lines([json.dumps(message)], collect_clocks=True)
        self.assertEqual(report["missing_fields"], 0)
        self.assertEqual(list(report["_clock_ts_values"]), [1100])

    def test_orderbook_event_context_excludes_malformed_levels(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "book.data.zip"
            messages = [
                {"type": "snapshot", "ts": 1000, "cts": 995,
                 "data": {"s": "BTCUSDT", "b": [["100", "1"]],
                          "a": [["101", "1"]], "u": 1, "seq": 10}},
                {"type": "delta", "ts": 1100, "cts": 1095,
                 "data": {"s": "BTCUSDT", "b": [["100", "1", "extra"]],
                          "a": [], "u": 2, "seq": 11}},
                {"type": "delta", "ts": 1200, "cts": 1195,
                 "data": {"s": "BTCUSDT", "b": [["100", "2"]], "a": [],
                          "u": 3, "seq": 12}},
            ]
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("book.data", "".join(json.dumps(x) + "\n" for x in messages))
            context = audit_orderbook_event_context(path, 1100, before=5, after=5)
            self.assertEqual(
                [x["ts_ms"] for x in context["ts"]["events_before_or_at_trade"]],
                [1000],
            )
            self.assertEqual(
                [x["ts_ms"] for x in context["ts"]["events_after_trade"]],
                [1200],
            )


    def test_orderbook_rejects_negative_and_out_of_range_integer_fields_atomically(self):
        invalid_fields = (
            ("ts", -1),
            ("cts", -1),
            ("u", -1),
            ("seq", -1),
            ("ts", 1 << 63),
            ("cts", 1 << 63),
            ("u", 1 << 63),
            ("seq", 1 << 63),
        )
        for field, invalid_value in invalid_fields:
            with self.subTest(field=field, invalid_value=invalid_value):
                valid_before = {
                    "type": "snapshot", "ts": 1000, "cts": 995,
                    "data": {"s": "BTCUSDT", "b": [["100", "1"]],
                             "a": [["101", "1"]], "u": 1, "seq": 10},
                }
                invalid = {
                    "type": "delta", "ts": 1050, "cts": 1045,
                    "data": {"s": "BTCUSDT", "b": [["100", "2"]],
                             "a": [], "u": 2, "seq": 11},
                }
                if field in ("ts", "cts"):
                    invalid[field] = invalid_value
                else:
                    invalid["data"][field] = invalid_value
                valid_after = {
                    "type": "delta", "ts": 1100, "cts": 1095,
                    "data": {"s": "BTCUSDT", "b": [["100", "3"]],
                             "a": [], "u": 3, "seq": 12},
                }

                report = audit_orderbook_lines(
                    [json.dumps(item) for item in (valid_before, invalid, valid_after)],
                    collect_clocks=True,
                )
                self.assertEqual(report["missing_fields"], 1)
                self.assertEqual(report["timestamp_regressions"], 0)
                self.assertEqual(report["cts_regressions"], 0)
                self.assertEqual(report["update_id_regressions"], 0)
                self.assertEqual(report["sequence_regressions"], 0)
                self.assertEqual(list(report["_clock_ts_values"]), [1000, 1100])
                self.assertEqual(list(report["_clock_cts_values"]), [995, 1095])
                self.assertEqual(report["max_delta_bid_entries"], 1)




    def test_orderbook_rejects_boolean_and_float_integer_fields_atomically(self):
        invalid_values = (True, 1.0)
        for field in ("ts", "cts", "u", "seq"):
            for invalid_value in invalid_values:
                with self.subTest(field=field, invalid_value=invalid_value):
                    valid_before = {
                        "type": "snapshot", "ts": 1000, "cts": 995,
                        "data": {"s": "BTCUSDT", "b": [["100", "1"]],
                                 "a": [["101", "1"]], "u": 1, "seq": 10},
                    }
                    invalid = {
                        "type": "delta", "ts": 1050, "cts": 1045,
                        "data": {"s": "BTCUSDT", "b": [["100", "2"]],
                                 "a": [], "u": 2, "seq": 11},
                    }
                    if field in ("ts", "cts"):
                        invalid[field] = invalid_value
                    else:
                        invalid["data"][field] = invalid_value
                    valid_after = {
                        "type": "delta", "ts": 1100, "cts": 1095,
                        "data": {"s": "BTCUSDT", "b": [["100", "3"]],
                                 "a": [], "u": 3, "seq": 12},
                    }
                    report = audit_orderbook_lines(
                        [json.dumps(item) for item in (valid_before, invalid, valid_after)],
                        collect_clocks=True,
                    )
                    self.assertEqual(report["missing_fields"], 1)
                    self.assertEqual(report["timestamp_regressions"], 0)
                    self.assertEqual(report["cts_regressions"], 0)
                    self.assertEqual(report["update_id_regressions"], 0)
                    self.assertEqual(report["sequence_regressions"], 0)
                    self.assertEqual(list(report["_clock_ts_values"]), [1000, 1100])
                    self.assertEqual(list(report["_clock_cts_values"]), [995, 1095])
                    self.assertEqual(report["max_delta_bid_entries"], 1)

if __name__ == "__main__":
    unittest.main()
