"""Project 2 cycle 216: count every explicit consecutive u=1 reset marker."""
import json
import unittest

from bybit_btc_orderbook_snapshot_delta_replay import replay_orderbook_lines
from test_bybit_btc_orderbook_reset_snapshot_cycle215 import message


class ConsecutiveResetSnapshotTests(unittest.TestCase):
    def test_consecutive_u_one_snapshots_are_each_counted_as_reset_signals(self):
        bids = [["100", "1"], ["99", "2"]]
        asks = [["101", "1"], ["102", "2"]]
        messages = [
            message("snapshot", 1000, 1001, 100, 10, bids, asks),
            message("delta", 1100, 1101, 101, 11, [["100", "1.5"]], []),
            message("snapshot", 1200, 1201, 1, 12,
                    [["100", "1.5"], ["99", "2"]], asks),
            # u=1 is an explicit restart marker even if the previous u was 1.
            message("snapshot", 1300, 1301, 1, 13,
                    [["100", "1.5"], ["99", "2"]], asks),
            message("delta", 1400, 1401, 2, 14, [], [["101", "1.25"]]),
        ]

        report = replay_orderbook_lines(
            [json.dumps(item) for item in messages], depth=2
        )

        self.assertEqual(report["snapshot_count"], 3)
        self.assertEqual(report["delta_count"], 2)
        self.assertEqual(report["reset_snapshots"], 2)
        self.assertEqual(report["update_id_regressions"], 0)
        self.assertEqual(report["update_id_gap_events"], 0)
        self.assertEqual(report["update_ids_skipped"], 0)
        self.assertEqual(report["sequence_regressions"], 0)


if __name__ == "__main__":
    unittest.main()
