"""Project 2 cycle 214: verify exact skipped update-ID arithmetic in replay."""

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


class UpdateIdGapCountTests(unittest.TestCase):
    def messages(self, delta_update_id):
        bids = [["100", "1"], ["99", "2"]]
        asks = [["101", "1"], ["102", "2"]]
        return [
            message("snapshot", 1000, 1001, 100, 10, bids, asks),
            message("delta", 1100, 1101, delta_update_id, 11, [], []),
            message("snapshot", 1200, 1201, delta_update_id + 1, 12, bids, asks),
        ]

    def replay(self, messages):
        return replay_orderbook_lines([json.dumps(item) for item in messages], depth=2)

    def test_gap_counter_reports_exact_number_of_skipped_update_ids(self):
        report = self.replay(self.messages(105))
        self.assertEqual(report["update_id_gap_events"], 1)
        self.assertEqual(report["update_ids_skipped"], 4)

    def test_consecutive_delta_does_not_increment_skipped_update_counter(self):
        report = self.replay(self.messages(101))
        self.assertEqual(report["update_id_gap_events"], 0)
        self.assertEqual(report["update_ids_skipped"], 0)


if __name__ == "__main__":
    unittest.main()
