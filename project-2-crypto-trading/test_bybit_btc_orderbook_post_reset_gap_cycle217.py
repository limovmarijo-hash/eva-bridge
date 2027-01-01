"""Project 2 cycle 217: measure update-ID gaps from the post-reset baseline."""
import json
import unittest

from bybit_btc_orderbook_snapshot_delta_replay import replay_orderbook_lines
from test_bybit_btc_orderbook_reset_snapshot_cycle215 import message


class PostResetGapAccountingTests(unittest.TestCase):
    def test_gap_after_service_reset_is_measured_from_reset_update_id(self):
        bids = [["100", "1"], ["99", "2"]]
        asks = [["101", "1"], ["102", "2"]]
        messages = [
            message("snapshot", 1000, 1001, 100, 10, bids, asks),
            message("delta", 1100, 1101, 101, 11, [["100", "1.5"]], []),
            message("snapshot", 1200, 1201, 1, 12,
                    [["100", "1.5"], ["99", "2"]], asks),
            # After reset u=1, delta u=4 skips exactly 2 IDs (2 and 3).
            message("delta", 1300, 1301, 4, 13, [], [["101", "1.25"]]),
        ]

        report = replay_orderbook_lines(
            [json.dumps(item) for item in messages], depth=2
        )

        self.assertEqual(report["snapshot_count"], 2)
        self.assertEqual(report["delta_count"], 2)
        self.assertEqual(report["reset_snapshots"], 1)
        self.assertEqual(report["update_id_regressions"], 0)
        self.assertEqual(report["update_id_gap_events"], 1)
        self.assertEqual(report["update_ids_skipped"], 2)
        self.assertEqual(report["sequence_regressions"], 0)


if __name__ == "__main__":
    unittest.main()
