from __future__ import annotations

import gzip
import json
from decimal import Decimal
import tempfile
import unittest
import zipfile
from pathlib import Path

from bybit_btc_event_window_scan import _first_snapshot_after_trade, _first_snapshot_markout, scan_orderbook_event_window, scan_trades_inside_book_gaps


def event(kind, ts, cts, symbol="BTCUSDT", update_id=1, sequence=10):
    return {
        "type": kind,
        "ts": ts,
        "cts": cts,
        "data": {
            "s": symbol,
            "b": [["100", "1"]],
            "a": [["101", "2"]],
            "u": update_id,
            "seq": sequence,
        },
    }


class BoundedEventWindowTests(unittest.TestCase):
    def make_archive(self, messages):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "book.data.zip"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(
                "nested/book.data",
                "".join(json.dumps(item) + "\n" for item in messages),
            )
        return path

    def test_retains_every_event_inside_independent_clock_windows(self):
        path = self.make_archive([
            event("snapshot", 900, 850, update_id=1, sequence=10),
            event("delta", 1000, 950, update_id=2, sequence=11),
            event("delta", 1100, 1050, update_id=3, sequence=12),
            event("snapshot", 1200, 1150, update_id=1, sequence=13),
            event("delta", 1300, 1250, update_id=2, sequence=14),
            event("delta", 1400, 1350, update_id=3, sequence=15),
            event("delta", 1100, 1100, symbol="ETHUSDT"),
        ])
        result = scan_orderbook_event_window(path, 1100, window_ms=100)
        ts = result["clocks"]["ts"]["events"]
        cts = result["clocks"]["cts"]["events"]
        self.assertEqual([item["timestamp_ms"] for item in ts], [1000, 1100, 1200])
        self.assertEqual([item["timestamp_ms"] for item in cts], [1050, 1150])
        self.assertEqual([item["type"] for item in ts], ["delta", "delta", "snapshot"])
        self.assertEqual(ts[2]["update_id"], 1)
        self.assertEqual(ts[2]["sequence"], 13)
        self.assertEqual(result["skipped"]["non_book_or_foreign_symbol"], 1)

    def test_window_is_inclusive_and_empty_results_are_explicit(self):
        path = self.make_archive([
            event("snapshot", 899, 899),
            event("delta", 1301, 1301),
        ])
        result = scan_orderbook_event_window(path, 1100, window_ms=200)
        self.assertEqual(result["clocks"]["ts"]["event_count"], 0)
        self.assertEqual(result["clocks"]["cts"]["event_count"], 0)
        self.assertEqual(result["window_start_ms"], 900)
        self.assertEqual(result["window_end_ms"], 1300)

    def test_rejects_bool_and_out_of_range_window_values(self):
        path = self.make_archive([event("snapshot", 1000, 1000)])
        for target, width, expected in (
            (True, 100, "book_event_integer_field_required"),
            (1000, True, "book_event_integer_field_required"),
            (1000, 0, "window_ms_out_of_range"),
            (1000, 120001, "window_ms_out_of_range"),
        ):
            with self.subTest(target=target, width=width):
                with self.assertRaisesRegex(ValueError, expected):
                    scan_orderbook_event_window(path, target, width)

    def test_trade_gap_context_counts_each_clock_independently(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trades.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
            stream.write(
                "timestamp,symbol,side,size,price,trdMatchID\n"
                "0.900,BTCUSDT,Buy,0.10,100.0,t-1\n"
                "1.000,BTCUSDT,Sell,0.20,101.0,t-2\n"
                "1.100,ETHUSDT,Buy,1,1000,foreign\n"
                "1.500,BTCUSDT,Buy,0.30,102.0,t-3\n"
                "2.000,BTCUSDT,Sell,0.40,103.0,t-4\n"
                "2.001,BTCUSDT,Buy,0.50,104.0,t-5\n"
            )
        result = scan_trades_inside_book_gaps(
            path, {"ts": (1000, 2000), "cts": (900, 1500)}
        )
        self.assertEqual(result["ts"]["trade_count"], 3)
        self.assertEqual(result["cts"]["trade_count"], 3)
        self.assertEqual(result["ts"]["side_counts"], {"Buy": 1, "Sell": 2})
        self.assertEqual(result["cts"]["side_counts"], {"Buy": 2, "Sell": 1})
        self.assertEqual(result["ts"]["first_trade"]["trdMatchID"], "t-2")
        self.assertEqual(result["ts"]["last_trade"]["trdMatchID"], "t-4")
        self.assertEqual(result["cts"]["first_trade"]["trdMatchID"], "t-1")
        self.assertEqual(result["cts"]["last_trade"]["trdMatchID"], "t-3")
        self.assertEqual(result["ts"]["total_size_by_side"]["Sell"], "0.60")
        self.assertEqual(result["ts"]["net_aggressive_size"], "-0.30")
        self.assertAlmostEqual(float(result["ts"]["signed_size_imbalance"]), -1 / 3)
        self.assertEqual(result["ts"]["first_to_last_price_change"], "2.0")
        self.assertAlmostEqual(float(result["ts"]["first_to_last_return_bps"]), 20000 / 101)
        self.assertEqual(result["cts"]["net_aggressive_size"], "0.20")
        self.assertAlmostEqual(float(result["cts"]["signed_size_imbalance"]), 1 / 3)
        self.assertEqual(result["cts"]["first_to_last_price_change"], "2.0")

    def test_trade_gap_context_rejects_invalid_interval_and_malformed_btc_timestamp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trades.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
            stream.write(
                "timestamp,symbol,side,size,price,trdMatchID\n"
                "not-a-time,BTCUSDT,Buy,0.1,100,t-1\n"
            )
        with self.assertRaisesRegex(ValueError, "trade_gap_interval_invalid"):
            scan_trades_inside_book_gaps(path, {"ts": (2, 1), "cts": (1, 2)})
        with self.assertRaisesRegex(ValueError, "trade_timestamp_invalid"):
            scan_trades_inside_book_gaps(path, {"ts": (1, 2), "cts": (1, 2)})

    def test_trade_gap_context_rejects_missing_in_gap_numeric_fields(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trades.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
            stream.write(
                "timestamp,symbol,side,size,price,trdMatchID\n"
                "1.000,BTCUSDT,Buy\n"
            )
        with self.assertRaisesRegex(ValueError, "trade_archive_row_invalid"):
            scan_trades_inside_book_gaps(path, {"ts": (1000, 1000), "cts": (1000, 1000)})

    def test_first_snapshot_must_follow_last_in_gap_trade_not_just_target(self):
        events = [
            {"type": "snapshot", "timestamp_ms": 1005},
            {"type": "delta", "timestamp_ms": 1008},
            {"type": "snapshot", "timestamp_ms": 1009},
            {"type": "snapshot", "timestamp_ms": 1010},
        ]
        last_trade = {"timestamp_ms": "1009.5", "price": "100"}
        selected = _first_snapshot_after_trade(events, last_trade)
        self.assertEqual(selected, {"type": "snapshot", "timestamp_ms": 1010})

    def test_first_snapshot_after_last_trade_is_strict_and_clock_local(self):
        events = [
            {"type": "snapshot", "timestamp_ms": 2000},
            {"type": "snapshot", "timestamp_ms": 2001},
        ]
        self.assertIsNone(
            _first_snapshot_after_trade(events, {"timestamp_ms": "2001.0"})
        )
        self.assertIsNone(_first_snapshot_after_trade(events, None))

    def test_first_following_snapshot_markout_is_signed_by_net_aggressor_flow(self):
        snapshot = {
            "type": "snapshot",
            "timestamp_ms": 2000,
            "best_bid": [["101", "1"]],
            "best_ask": [["103", "2"]],
        }
        last_trade = {"price": "100", "side": "Buy"}
        buyer_flow = _first_snapshot_markout(snapshot, last_trade, Decimal("0.3"))
        seller_flow = _first_snapshot_markout(snapshot, last_trade, Decimal("-0.3"))
        self.assertEqual(buyer_flow["status"], "measured")
        self.assertEqual(buyer_flow["mid_price"], "102")
        self.assertEqual(buyer_flow["raw_markout_bps"], "200.00")
        self.assertEqual(buyer_flow["net_flow_aligned_markout_bps"], "200.00")
        self.assertEqual(seller_flow["net_flow_aligned_markout_bps"], "-200.00")
        self.assertEqual(
            _first_snapshot_markout(None, last_trade, Decimal("0.3"))["status"],
            "unavailable_no_snapshot_or_trade",
        )

    def test_malformed_json_fails_closed(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "book.data.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("book.data", '{"type":')
        with self.assertRaises(json.JSONDecodeError):
            scan_orderbook_event_window(path, 1000, 100)

    def test_nonstandard_json_constants_fail_closed(self):
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(token=token), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "book.data.zip"
                raw = (
                    '{"type":"delta","data":{"s":"BTCUSDT","ts":1000,'
                    '"cts":1000,"u":1,"seq":1,"b":[],"a":[]},'
                    '"extension":' + token + '}'
                )
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("book.data", raw)
                with self.assertRaisesRegex(ValueError, "nonstandard_json_constant"):
                    scan_orderbook_event_window(path, 1000, 100)

    def test_trade_timestamp_preserves_sub_millisecond_precision(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trades.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
            stream.write(
                "timestamp,symbol,side,size,price,trdMatchID\n"
                "1.0001,BTCUSDT,Buy,0.1,100,t-precision\n"
            )
        result = scan_trades_inside_book_gaps(
            path, {"ts": (1000, 1001), "cts": (1000, 1001)}
        )
        self.assertEqual(result["ts"]["trade_count"], 1)
        self.assertEqual(result["ts"]["first_trade"]["timestamp_ms"], "1000.1")
        self.assertEqual(result["ts"]["last_trade"]["trdMatchID"], "t-precision")

    def test_trade_timestamp_preserves_digits_beyond_decimal_context_precision(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trades.csv.gz"
        exact_timestamp_ms = "1000.00000000000000000000000001"
        with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
            stream.write(
                "timestamp,symbol,side,size,price,trdMatchID\n"
                "1.00000000000000000000000000001,BTCUSDT,Buy,0.1,100,t-long-precision\n"
            )
        result = scan_trades_inside_book_gaps(
            path, {"ts": (1000, 1001), "cts": (1000, 1001)}
        )
        self.assertEqual(result["ts"]["trade_count"], 1)
        self.assertEqual(result["ts"]["first_trade"]["timestamp_ms"], exact_timestamp_ms)
        self.assertEqual(result["cts"]["first_trade"]["timestamp_ms"], exact_timestamp_ms)


    def test_trade_archive_rejects_duplicate_csv_headers(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trades.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
            stream.write(
                "timestamp,symbol,side,size,price,trdMatchID,price\n"
                "1.000,BTCUSDT,Buy,0.1,100,t-duplicate,999\n"
            )
        with self.assertRaisesRegex(ValueError, "trade_archive_schema_invalid"):
            scan_trades_inside_book_gaps(
                path, {"ts": (1000, 1000), "cts": (1000, 1000)}
            )


    def test_trade_archive_rejects_rows_with_surplus_columns(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trades.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
            stream.write(
                "timestamp,symbol,side,size,price,trdMatchID\n"
                "1.000,BTCUSDT,Buy,0.1,100,t-extra,unexpected\n"
            )
        with self.assertRaisesRegex(ValueError, "trade_archive_row_invalid"):
            scan_trades_inside_book_gaps(
                path, {"ts": (1000, 1000), "cts": (1000, 1000)}
            )

    def test_trade_archive_rejects_empty_or_padded_symbols_before_filtering(self):
        for symbol in ("", "   ", " BTCUSDT "):
            with self.subTest(symbol=repr(symbol)), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "trades.csv.gz"
                with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                    stream.write(
                        "timestamp,symbol,side,size,price,trdMatchID\n"
                        + f"1.000,{symbol},Buy,0.1,100,t-invalid-symbol\n"
                    )
                with self.assertRaisesRegex(ValueError, "trade_archive_row_invalid"):
                    scan_trades_inside_book_gaps(
                        path, {"ts": (1000, 1000), "cts": (1000, 1000)}
                    )

    def test_trade_archive_rejects_malformed_csv_quoting(self):
        malformed_rows = (
            '1.000,BTCUSDT,Buy,0.1,100,"unterminated\n',
            '1.000,BTCUSDT,Buy,0.1,100,"id"trailing\n',
        )
        for row in malformed_rows:
            with self.subTest(row=row), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "trades.csv.gz"
                with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                    stream.write(
                        "timestamp,symbol,side,size,price,trdMatchID\n" + row
                    )
                with self.assertRaisesRegex(ValueError, "trade_archive_row_invalid"):
                    scan_trades_inside_book_gaps(
                        path, {"ts": (1000, 1000), "cts": (1000, 1000)}
                    )

    def test_trade_archive_rejects_invalid_utf8_rows(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trades.csv.gz"
        with gzip.open(path, "wb") as stream:
            stream.write(
                b"timestamp,symbol,side,size,price,trdMatchID\\n"
                b"1.000,BTCUSDT,Buy,0.1,100,"
                + bytes([0xff])
                + b"\\n"
            )
        with self.assertRaisesRegex(ValueError, "trade_archive_row_invalid"):
            scan_trades_inside_book_gaps(
                path, {"ts": (1000, 1000), "cts": (1000, 1000)}
            )

    def test_trade_archive_rejects_rows_with_missing_columns(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "trades.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
            stream.write(
                "timestamp,symbol,side,size,price,trdMatchID\n"
                "1.000\n"
            )
        with self.assertRaisesRegex(ValueError, "trade_archive_row_invalid"):
            scan_trades_inside_book_gaps(
                path, {"ts": (1000, 1000), "cts": (1000, 1000)}
            )

if __name__ == "__main__":
    unittest.main()
