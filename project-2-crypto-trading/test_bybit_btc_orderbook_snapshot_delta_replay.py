import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from bybit_btc_orderbook_snapshot_delta_replay import (
    replay_orderbook_archive,
    replay_orderbook_lines,
)


def message(kind, ts, cts, update_id, sequence, bids, asks):
    return {
        "topic": "orderbook.200.BTCUSDT",
        "type": kind,
        "ts": ts,
        "cts": cts,
        "data": {
            "s": "BTCUSDT",
            "b": bids,
            "a": asks,
            "u": update_id,
            "seq": sequence,
        },
    }


class BybitBtcSnapshotDeltaReplayTests(unittest.TestCase):
    def _valid_messages(self):
        return [
            message("snapshot", 1000, 998, 1, 10,
                    [["100", "1"], ["99", "2"]],
                    [["101", "1"], ["102", "2"]]),
            message("delta", 1100, 1098, 2, 11,
                    [["100", "1.5"], ["99", "0"], ["98", "0.5"]],
                    [["102", "2.5"]]),
            message("snapshot", 1200, 1198, 3, 12,
                    [["100", "1.5"], ["98", "0.5"]],
                    [["101", "1"], ["102", "2.5"]]),
        ]

    def test_replays_deltas_and_matches_next_snapshot_exactly(self):
        lines = [json.dumps(item) for item in self._valid_messages()]
        report = replay_orderbook_lines(lines, depth=2)
        self.assertEqual(report["snapshot_count"], 2)
        self.assertEqual(report["delta_count"], 1)
        self.assertEqual(report["snapshot_comparisons"][0]["matches"], True)
        self.assertTrue(report["final_snapshot_matches"])
        self.assertTrue(report["all_snapshot_comparisons_match"])
        self.assertEqual(report["zero_size_deletions"], 1)
        self.assertEqual(report["deletion_misses"], 0)

    def test_detects_size_mismatch_at_final_snapshot(self):
        messages = self._valid_messages()
        messages[-1]["data"]["a"][1][1] = "2.6"
        report = replay_orderbook_lines([json.dumps(item) for item in messages], depth=2)
        self.assertFalse(report["final_snapshot_matches"])
        self.assertFalse(report["all_snapshot_comparisons_match"])
        self.assertEqual(
            report["snapshot_comparisons"][-1]["ask"]["size_mismatch_count"], 1
        )

    def test_records_update_id_gaps_without_silently_repairing(self):
        messages = self._valid_messages()
        messages[1]["data"]["u"] = 4
        messages[-1]["data"]["u"] = 5
        report = replay_orderbook_lines([json.dumps(item) for item in messages], depth=2)
        self.assertEqual(report["update_id_gap_events"], 1)
        self.assertEqual(report["update_ids_skipped"], 2)

    def test_delta_before_initial_snapshot_is_not_accepted(self):
        delta = message("delta", 1100, 1098, 2, 11, [["100", "1"]], [])
        report = replay_orderbook_lines([json.dumps(delta)], depth=2)
        self.assertEqual(report["parse_errors"], 1)
        self.assertEqual(report["snapshot_count"], 0)

    def test_replay_archive_reads_zip_member_to_eof(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "book.data.zip"
            lines = "\n".join(json.dumps(item) for item in self._valid_messages()) + "\n"
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("book.data", lines)
            report = replay_orderbook_archive(path, depth=2)
            self.assertTrue(report["zip_crc_checked"])
            self.assertEqual(report["member_name"], "book.data")
            self.assertTrue(report["all_snapshot_comparisons_match"])


if __name__ == "__main__":
    unittest.main()
