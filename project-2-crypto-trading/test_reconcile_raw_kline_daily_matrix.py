import unittest
from unittest.mock import patch

from reconcile_raw_kline_daily_matrix import reconcile_manifest


def entry(day="2026-12-20", symbol="BTCUSDT"):
    return {
        "date": day, "symbol": symbol,
        "raw_zip": f"/tmp/{symbol}-trades-{day}.zip",
        "raw_checksum": f"/tmp/{symbol}-trades-{day}.zip.CHECKSUM",
        "kline_zip": f"/tmp/{symbol}-1d-{day}.zip",
        "kline_checksum": f"/tmp/{symbol}-1d-{day}.zip.CHECKSUM",
    }


class RawKlineDailyMatrixTests(unittest.TestCase):
    @patch("reconcile_raw_kline_daily_matrix.reconcile")
    def test_all_pairs_exactly_reconciled(self, reconcile):
        reconcile.side_effect = [
            {"date_utc": "2026-12-20", "status": "VOLUME_RECONCILED"},
            {"date_utc": "2026-12-21", "status": "VOLUME_RECONCILED"},
        ]
        report = reconcile_manifest([entry(), entry("2026-12-21")])
        self.assertEqual(report["overall_status"], "RAW_KLINE_DAILY_RECONCILED")
        self.assertEqual(report["pair_count"], 2)
        self.assertEqual(reconcile.call_count, 2)

    @patch("reconcile_raw_kline_daily_matrix.reconcile")
    def test_preserves_review_required_as_valid_report(self, reconcile):
        reconcile.side_effect = [
            {"date_utc": "2026-12-20", "status": "VOLUME_RECONCILED"},
            {"date_utc": "2026-12-21", "status": "REVIEW_REQUIRED",
             "base_volume_difference": "0.001"},
        ]
        report = reconcile_manifest([entry(), entry("2026-12-21")])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")
        self.assertEqual(report["results"][1]["base_volume_difference"], "0.001")

    def test_rejects_empty_manifest(self):
        with self.assertRaisesRegex(ValueError, "nonempty_list"):
            reconcile_manifest([])

    def test_rejects_duplicate_day_symbol_pairs_before_io(self):
        with patch("reconcile_raw_kline_daily_matrix.reconcile") as reconcile:
            with self.assertRaisesRegex(ValueError, "manifest_duplicate_date_symbol"):
                reconcile_manifest([entry(), entry()])
            reconcile.assert_not_called()

    def test_rejects_unknown_manifest_fields(self):
        value = entry()
        value["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "schema_invalid"):
            reconcile_manifest([value])

    def test_rejects_invalid_date_symbol_and_empty_path(self):
        with self.assertRaisesRegex(ValueError, "date_invalid"):
            reconcile_manifest([entry("2026-02-30")])
        with self.assertRaisesRegex(ValueError, "symbol_invalid"):
            reconcile_manifest([entry(symbol="../BTCUSDT")])
        value = entry()
        value["raw_zip"] = ""
        with self.assertRaisesRegex(ValueError, "raw_zip_invalid"):
            reconcile_manifest([value])


if __name__ == "__main__":
    unittest.main()
