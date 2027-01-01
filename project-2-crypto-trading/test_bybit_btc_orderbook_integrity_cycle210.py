"""Project 2 cycle 210: fail closed on incomplete snapshot evidence counts."""
import unittest

from bybit_btc_orderbook_snapshot_delta_replay import book_integrity_passed


class SnapshotEvidenceCountTests(unittest.TestCase):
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

    def test_complete_snapshot_evidence_passes(self):
        self.assertTrue(book_integrity_passed(self.valid_report()))

    def test_snapshot_depth_evidence_count_must_match_snapshot_count(self):
        mutations = (
            lambda report: report.update(snapshot_count=3),
            lambda report: report["snapshot_depths"].pop(),
            lambda report: report["snapshot_depths"].append(
                {"ts": 1300, "cts": 1298, "update_id": 4, "bid_levels": 200, "ask_levels": 200}
            ),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                report = self.valid_report()
                mutate(report)
                self.assertFalse(book_integrity_passed(report))

    def test_snapshot_comparison_count_must_equal_snapshot_count_minus_one(self):
        mutations = (
            lambda report: report["snapshot_comparisons"].clear(),
            lambda report: report["snapshot_comparisons"].append({"matches": True}),
            lambda report: report.update(snapshot_count=3),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                report = self.valid_report()
                mutate(report)
                self.assertFalse(book_integrity_passed(report))

    def test_snapshot_and_message_counts_must_be_actual_integers(self):
        for field, value in (
            ("snapshot_count", 2.0),
            ("snapshot_count", True),
            ("message_count", 3.0),
            ("message_count", True),
        ):
            with self.subTest(field=field, value=value):
                report = self.valid_report()
                report[field] = value
                self.assertFalse(book_integrity_passed(report))


if __name__ == "__main__":
    unittest.main()
