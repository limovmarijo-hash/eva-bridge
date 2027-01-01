"""Project 2 cycle 220: strict JSON rejection in bounded event-context reads."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from bybit_btc_daily_archive_audit import audit_orderbook_event_context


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


class StrictEventContextJsonTests(unittest.TestCase):
    def test_event_context_excludes_escaped_duplicate_keys_and_nonstandard_constants(self):
        first = book_event("snapshot", 1000, 995, 1, 10)
        last = book_event("delta", 2000, 1995, 2, 11)
        malformed = [
            # These two spellings decode to the same object key.
            '{"type":"delta","ts":1600,"cts":1595,'
            '"data":{"s":"BTCUSDT","\\u0073":"ETHUSDT","b":[],"a":[],"u":3,"seq":12}}',
            '{"type":"delta","ts":1800,"cts":1795,'
            '"data":{"s":"BTCUSDT","b":[],"a":[],"u":4,"seq":13},'
            '"extension":-Infinity}',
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
