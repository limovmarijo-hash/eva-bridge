from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from bybit_btc_event_window_scan import scan_orderbook_event_window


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

    def test_malformed_json_fails_closed(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "book.data.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("book.data", '{"type":')
        with self.assertRaises(json.JSONDecodeError):
            scan_orderbook_event_window(path, 1000, 100)


if __name__ == "__main__":
    unittest.main()
