import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from project2_linear_archive_schema_probe import SAMPLES, summarize_event


class ArchiveSchemaProbeTests(unittest.TestCase):
    def test_only_first_training_day_btc_and_sol_are_selected(self):
        self.assertEqual({item["symbol"] for item in SAMPLES}, {"BTCUSDT", "SOLUSDT"})
        self.assertTrue(all("2026-12-26" in item["url"] for item in SAMPLES))
        self.assertTrue(all("linear/" in item["url"] for item in SAMPLES))

    def test_event_summary_reports_structure_without_market_values(self):
        event = {
            "topic": "orderbook.200.BTCUSDT",
            "type": "snapshot",
            "ts": 123,
            "cts": 124,
            "data": {"s": "BTCUSDT", "u": 7, "seq": 8, "b": [["100", "1"]], "a": [["101", "2"]]},
        }
        summary = summarize_event(event)
        self.assertEqual(summary["event_type"], "snapshot")
        self.assertEqual(summary["data_symbol"], "BTCUSDT")
        self.assertEqual(summary["bid_levels"], 1)
        self.assertEqual(summary["ask_levels"], 1)
        self.assertNotIn("b", summary)
        self.assertNotIn("a", summary)

    def test_non_object_event_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "event_must_be_json_object"):
            summarize_event([])


if __name__ == "__main__":
    unittest.main()
