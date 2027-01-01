"""Project 2 cycle 215: verify update-ID accounting across reset snapshots."""
import json
import unittest

from bybit_btc_orderbook_snapshot_delta_replay import replay_orderbook_lines


def message(kind, ts, cts, update_id, sequence, bids, asks):
    return {
        "topic": "orderbook.200.BTCUSDT",
        "type": kind,
        "ts": ts,
        "cts": cts,
        "data": {"s": "BTCUSDT", "b": bids, "a": asks, "u": update_id, "seq": sequence},
    }


class ResetSnapshotUpdateIdTests(unittest.TestCase):
    def test_restart_snapshot_resets_update_id_chain_without_counting_a_gap(self):
        bids = [["100", "1"], ["99", "2"]]
        asks = [["101", "1"], ["102", "2"]]
        messages = [
            message("snapshot", 1000, 1001, 100, 10, bids, asks),
            message("delta", 1100, 1101, 101, 11, [["100", "1.5"]], []),
            # Bybit documents u=1 as a service-restart snapshot: replace the book.
            message("snapshot", 1200, 1201, 1, 12,
                    [["100", "1.5"], ["99", "2"]],
                    [["101", "1"], ["102", "2"]]),
            message("delta", 1300, 1301, 2, 13, [], [["101", "1.25"]]),
        ]

        report = replay_orderbook_lines(
            [json.dumps(item) for item in messages], depth=2
        )

        self.assertEqual(report["snapshot_count"], 2)
        self.assertEqual(report["delta_count"], 2)
        self.assertEqual(report["reset_snapshots"], 1)
        self.assertEqual(report["update_id_regressions"], 0)
        self.assertEqual(report["update_id_gap_events"], 0)
        self.assertEqual(report["update_ids_skipped"], 0)


if __name__ == "__main__":
    unittest.main()
