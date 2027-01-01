import io
import json
import unittest

from project2_linear_training_sequence_audit import analyze_jsonl, archive_specs


def event(kind, u, seq, ts, *, symbol="BTCUSDT", bids=None, asks=None):
    return {
        "topic": f"orderbook.200.{symbol}",
        "type": kind,
        "ts": ts,
        "cts": ts,
        "data": {
            "s": symbol, "u": u, "seq": seq,
            "b": bids if bids is not None else [["100", "1"]],
            "a": asks if asks is not None else [["101", "1"]],
        },
    }


class SequenceInventoryTests(unittest.TestCase):
    def test_exact_eight_pinned_training_archives(self):
        specs = archive_specs()
        self.assertEqual(len(specs), 8)
        self.assertEqual(len({item["expected_sha256"] for item in specs}), 8)
        self.assertTrue(all(item["date"] in ("2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29") for item in specs))

    def test_counts_snapshot_delta_and_monotonic_sequences(self):
        rows = [
            event("snapshot", 1, 100, 1000),
            event("delta", 2, 101, 1001, bids=[["100", "0"]], asks=[]),
            event("delta", 3, 103, 1002),
        ]
        stats = analyze_jsonl(io.StringIO("\n".join(json.dumps(row) for row in rows)), "BTCUSDT")
        self.assertEqual(stats["records"], 3)
        self.assertEqual(stats["snapshots"], 1)
        self.assertEqual(stats["deltas"], 2)
        self.assertEqual(stats["u_non_increasing"], 0)
        self.assertEqual(stats["seq_non_increasing"], 0)
        self.assertEqual(stats["seq_jumps_gt_one"], 1)
        self.assertEqual(stats["zero_size_delta_levels"], 1)

    def test_rejects_mismatched_topic_and_symbol(self):
        row = event("delta", 2, 2, 1001, symbol="SOLUSDT")
        stats = analyze_jsonl(io.StringIO(json.dumps(row)), "BTCUSDT")
        self.assertEqual(stats["topic_mismatches"], 1)
        self.assertEqual(stats["symbol_mismatches"], 1)

    def test_duplicate_pair_is_counted_once_and_transition_is_identified(self):
        rows = [
            event("snapshot", 7, 70, 1000),
            event("delta", 7, 70, 1001),
        ]
        stats = analyze_jsonl(io.StringIO("\\n".join(json.dumps(row) for row in rows)), "BTCUSDT")
        self.assertEqual(stats["u_non_increasing"], 1)
        self.assertEqual(stats["seq_non_increasing"], 1)
        self.assertEqual(stats["duplicate_consecutive_u_seq"], 1)
        self.assertEqual(stats["u_non_increasing_snapshot_to_delta"], 1)
        self.assertEqual(stats["seq_non_increasing_snapshot_to_delta"], 1)
        self.assertEqual(
            stats["first_non_increasing_transition"],
            {
                "from_type": "snapshot", "to_type": "delta",
                "previous_u": 7, "current_u": 7,
                "previous_seq": 70, "current_seq": 70,
                "delta_u": 0, "delta_seq": 0,
            },
        )

    def test_snapshot_u_one_after_delta_is_classified_as_reset(self):
        rows = [
            event("snapshot", 10, 100, 1000),
            event("delta", 11, 101, 1001),
            event("snapshot", 1, 102, 1002),
        ]
        stats = analyze_jsonl(io.StringIO("\\n".join(json.dumps(row) for row in rows)), "BTCUSDT")
        self.assertEqual(stats["snapshot_after_first"], 1)
        self.assertEqual(stats["snapshot_following_delta"], 1)
        self.assertEqual(stats["snapshot_reset_to_one"], 1)
        self.assertEqual(stats["u_non_increasing"], 1)
        self.assertEqual(stats["u_non_increasing_delta_to_delta"], 0)

    def test_invalid_json_and_nonpositive_levels_are_counted(self):
        row = event("delta", 2, 2, 1001, bids=[["100", "-1"]])
        stats = analyze_jsonl(io.StringIO("not-json\n" + json.dumps(row)), "BTCUSDT")
        self.assertEqual(stats["invalid_json"], 1)
        self.assertEqual(stats["invalid_levels"], 1)


if __name__ == "__main__":
    unittest.main()
