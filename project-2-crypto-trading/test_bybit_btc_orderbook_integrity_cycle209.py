"""Project 2 cycle 209: strict fail-closed order-book replay integrity gates."""
import json
import unittest

from bybit_btc_orderbook_snapshot_delta_replay import (
    book_integrity_passed,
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


class ReplayIntegrityGateTests(unittest.TestCase):
    def valid_report(self):
        return {
            "message_count": 3,
            "zip_crc_checked": True,
            "parse_errors": 0,
            "missing_fields": 0,
            "symbol_mismatches": 0,
            "timestamp_regressions": 0,
            "cts_regressions": 0,
            "update_id_regressions": 0,
            "reset_snapshots": 0,
            "update_id_gap_events": 0,
            "update_ids_skipped": 0,
            "sequence_regressions": 0,
            "deletion_misses": 0,
            "invalid_top_of_book_events": 0,
            "snapshot_count": 2,
            "snapshot_depths": [
                {"ts": 1000, "cts": 998, "update_id": 1, "bid_levels": 200, "ask_levels": 200},
                {"ts": 1200, "cts": 1198, "update_id": 3, "bid_levels": 200, "ask_levels": 200},
            ],
            "snapshot_comparisons": [{"matches": True}],
            "final_snapshot_matches": True,
            "all_snapshot_comparisons_match": True,
        }

    def test_valid_complete_replay_passes(self):
        self.assertTrue(book_integrity_passed(self.valid_report()))

    def test_each_pre_registered_integrity_defect_fails_closed(self):
        defect_fields = (
            "parse_errors",
            "missing_fields",
            "symbol_mismatches",
            "timestamp_regressions",
            "cts_regressions",
            "update_id_regressions",
            "reset_snapshots",
            "update_id_gap_events",
            "sequence_regressions",
            "deletion_misses",
            "invalid_top_of_book_events",
        )
        for field in defect_fields:
            with self.subTest(field=field):
                report = self.valid_report()
                report[field] = 1
                self.assertFalse(book_integrity_passed(report))

    def test_missing_integrity_counter_or_crc_evidence_fails_closed(self):
        report = self.valid_report()
        del report["deletion_misses"]
        self.assertFalse(book_integrity_passed(report))
        report = self.valid_report()
        del report["zip_crc_checked"]
        self.assertFalse(book_integrity_passed(report))

    def test_missing_or_mismatched_snapshot_evidence_fails_closed(self):
        for mutation in (
            lambda report: report.update(snapshot_depths=[]),
            lambda report: report.update(snapshot_comparisons=[]),
            lambda report: report.update(final_snapshot_matches=False),
            lambda report: report.update(all_snapshot_comparisons_match=False),
            lambda report: report.update(snapshot_count=1),
            lambda report: report["snapshot_depths"][0].update(bid_levels=199),
        ):
            with self.subTest(mutation=mutation):
                report = self.valid_report()
                mutation(report)
                self.assertFalse(book_integrity_passed(report))

    def test_raw_lines_cannot_claim_archive_crc_verification(self):
        messages = [
            message("snapshot", 1000, 998, 1, 10,
                    [["100", "1"], ["99", "2"]],
                    [["101", "1"], ["102", "2"]]),
            message("delta", 1100, 1098, 2, 11,
                    [["100", "1.5"]], []),
            message("snapshot", 1200, 1198, 3, 12,
                    [["100", "1.5"], ["99", "2"]],
                    [["101", "1"], ["102", "2"]]),
        ]
        report = replay_orderbook_lines(
            [json.dumps(item) for item in messages], depth=2
        )
        self.assertFalse(report["zip_crc_checked"])
        self.assertFalse(book_integrity_passed(report))

    def test_crossed_book_event_is_counted_even_if_later_snapshot_matches(self):
        messages = [
            message("snapshot", 1000, 998, 1, 10,
                    [["102", "1"], ["100", "2"], ["99", "1"]],
                    [["101", "1"], ["103", "2"], ["104", "1"]]),
            message("delta", 1100, 1098, 2, 11,
                    [["102", "0"]], [["103", "0"], ["102", "2"]]),
            message("snapshot", 1200, 1198, 3, 12,
                    [["100", "2"], ["99", "1"]],
                    [["101", "1"], ["102", "2"]]),
        ]
        report = replay_orderbook_lines(
            [json.dumps(item) for item in messages], depth=2
        )
        self.assertEqual(report["invalid_top_of_book_events"], 1)
        self.assertTrue(report["final_snapshot_matches"])
        self.assertFalse(book_integrity_passed(report))


if __name__ == "__main__":
    unittest.main()
