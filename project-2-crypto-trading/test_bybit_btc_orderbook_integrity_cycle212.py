"""Project 2 cycle 212: require complete typed snapshot identity metadata."""

import unittest

from bybit_btc_orderbook_snapshot_delta_replay import book_integrity_passed


class SnapshotIdentityEvidenceTests(unittest.TestCase):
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
                {"ts": 1000, "cts": 1001, "update_id": 1,
                 "bid_levels": 200, "ask_levels": 200},
                {"ts": 1002, "cts": 1003, "update_id": 2,
                 "bid_levels": 200, "ask_levels": 200},
            ],
            "snapshot_comparisons": [{"matches": True}],
            "final_snapshot_matches": True,
            "all_snapshot_comparisons_match": True,
        }

    def test_each_snapshot_requires_positive_integer_identity_fields(self):
        for field in ("ts", "cts", "update_id"):
            for value in (None, False, 0.0, "1000", 0):
                with self.subTest(field=field, value=value):
                    report = self.valid_report()
                    report["snapshot_depths"][0][field] = value
                    self.assertFalse(book_integrity_passed(report))

    def test_missing_identity_field_is_rejected(self):
        for field in ("ts", "cts", "update_id"):
            with self.subTest(field=field):
                report = self.valid_report()
                del report["snapshot_depths"][1][field]
                self.assertFalse(book_integrity_passed(report))

    def test_complete_integer_snapshot_identity_evidence_passes(self):
        self.assertTrue(book_integrity_passed(self.valid_report()))


if __name__ == "__main__":
    unittest.main()
