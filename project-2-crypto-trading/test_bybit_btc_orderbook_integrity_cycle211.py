"""Project 2 cycle 211: require integer integrity counters and depth evidence."""
import unittest

from bybit_btc_orderbook_snapshot_delta_replay import book_integrity_passed


class IntegrityEvidenceTypeTests(unittest.TestCase):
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
                {"ts": 1000, "cts": 1001, "update_id": 1, "bid_levels": 200, "ask_levels": 200},
                {"ts": 1002, "cts": 1003, "update_id": 2, "bid_levels": 200, "ask_levels": 200},
            ],
            "snapshot_comparisons": [{"matches": True}],
            "final_snapshot_matches": True,
            "all_snapshot_comparisons_match": True,
        }

    def test_every_integrity_counter_must_be_an_actual_integer_zero(self):
        counters = (
            "parse_errors", "missing_fields", "symbol_mismatches",
            "timestamp_regressions", "cts_regressions",
            "update_id_regressions", "reset_snapshots",
            "update_id_gap_events", "sequence_regressions",
            "deletion_misses", "invalid_top_of_book_events",
        )
        for field in counters:
            for value in (False, 0.0, "0"):
                with self.subTest(field=field, value=value):
                    report = self.valid_report()
                    report[field] = value
                    self.assertFalse(book_integrity_passed(report))

    def test_each_snapshot_depth_must_be_an_actual_integer(self):
        for field in ("bid_levels", "ask_levels"):
            for value in (200.0, True):
                with self.subTest(field=field, value=value):
                    report = self.valid_report()
                    report["snapshot_depths"][0][field] = value
                    self.assertFalse(book_integrity_passed(report))

    def test_valid_integer_evidence_still_passes(self):
        self.assertTrue(book_integrity_passed(self.valid_report()))


if __name__ == "__main__":
    unittest.main()
