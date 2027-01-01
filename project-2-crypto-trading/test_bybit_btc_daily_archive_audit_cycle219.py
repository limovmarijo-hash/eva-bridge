"""Project 2 cycle 219: strict JSON parsing in daily Bybit book audit paths."""
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from bybit_btc_daily_archive_audit import audit_orderbook_event_context, audit_orderbook_lines


def book_event(kind, ts, cts, update_id, sequence):
    return {
        "type": kind,
        "ts": ts,
        "cts": cts,
        "data": {
            "s": "BTCUSDT",
            "b": [["100", "1"]],
            "a": [["101", "1"]],
            "u": update_id,
            "seq": sequence,
        },
    }


class StrictDailyBookJsonTests(unittest.TestCase):
    def test_daily_book_audit_rejects_duplicate_keys_and_nonstandard_constants(self):
        first = book_event("snapshot", 1000, 995, 1, 10)
        last = book_event("delta", 1100, 1095, 2, 11)
        malformed = [
            '{"type":"snapshot","type":"trade","ts":9000,"cts":8995,'
            '"data":{"s":"BTCUSDT","b":[],"a":[],"u":90,"seq":900}}',
            '{"type":"snapshot","ts":9000,"cts":8995,'
            '"data":{"s":"BTCUSDT","s":"ETHUSDT","b":[],"a":[],"u":90,"seq":900}}',
            '{"type":"snapshot","ts":9000,"cts":8995,'
            '"data":{"s":"BTCUSDT","\\u0073":"ETHUSDT","b":[],"a":[],"u":90,"seq":900}}',
            '{"type":"delta","ts":9000,"cts":8995,'
            '"data":{"s":"BTCUSDT","b":[],"a":[],"u":90,"seq":900},"extension":NaN}',
            '{"type":"delta","ts":9000,"cts":8995,'
            '"data":{"s":"BTCUSDT","b":[],"a":[],"u":90,"seq":900},"extension":Infinity}',
            '{"type":"delta","ts":9000,"cts":8995,'
            '"data":{"s":"BTCUSDT","b":[],"a":[],"u":90,"seq":900},"extension":-Infinity}',
        ]

        report = audit_orderbook_lines(
            [json.dumps(first), *malformed, json.dumps(last)],
            collect_clocks=True,
        )

        self.assertEqual(report["parse_errors"], 6)
        self.assertEqual(report["message_count"], 2)
        self.assertEqual(report["first_timestamp"], 1000)
        self.assertEqual(report["last_timestamp"], 1100)
        self.assertEqual(report["first_cts"], 995)
        self.assertEqual(report["last_cts"], 1095)
        self.assertEqual(list(report["_clock_ts_values"]), [1000, 1100])
        self.assertEqual(list(report["_clock_cts_values"]), [995, 1095])

    def test_event_context_ignores_ambiguous_and_nonstandard_book_events(self):
        first = book_event("snapshot", 1000, 995, 1, 10)
        last = book_event("delta", 2000, 1995, 2, 11)
        malformed = [
            '{"type":"delta","type":"snapshot","ts":1600,"cts":1595,'
            '"data":{"s":"BTCUSDT","b":[],"a":[],"u":3,"seq":12}}',
            '{"type":"delta","ts":1700,"cts":1695,'
            '"data":{"s":"BTCUSDT","s":"ETHUSDT","b":[],"a":[],"u":4,"seq":13}}',
            '{"type":"delta","ts":1800,"cts":1795,'
            '"data":{"s":"BTCUSDT","b":[],"a":[],"u":5,"seq":14},"extension":NaN}',
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "book.data.zip"
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr(
                    "book.data",
                    "\n".join([json.dumps(first), *malformed, json.dumps(last)]) + "\n",
                )

            context = audit_orderbook_event_context(
                path, target_trade_timestamp_ms=1500, before=2, after=2
            )

        for clock in ("ts", "cts"):
            with self.subTest(clock=clock):
                self.assertEqual(
                    [item["ts_ms"] for item in context[clock]["events_before_or_at_trade"]],
                    [1000],
                )
                self.assertEqual(
                    [item["ts_ms"] for item in context[clock]["events_after_trade"]],
                    [2000],
                )


if __name__ == "__main__":
    unittest.main()
