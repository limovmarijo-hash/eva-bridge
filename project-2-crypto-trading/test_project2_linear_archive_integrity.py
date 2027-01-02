import tempfile
import unittest
import zipfile
from pathlib import Path

from project2_linear_archive_integrity import archive_specs, validate_zip


class ArchiveIntegrityTests(unittest.TestCase):
    def test_exact_eight_training_archives_exclude_holdout_and_quality_day(self):
        specs = archive_specs()
        self.assertEqual(len(specs), 8)
        self.assertEqual({item["symbol"] for item in specs}, {"BTCUSDT", "SOLUSDT"})
        self.assertEqual({item["date"] for item in specs}, set(
            ("2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29")
        ))
        self.assertTrue(all("/orderbook/linear/" in item["url"] for item in specs))

    def test_valid_zip_crc_and_member_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.zip"
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("sample.jsonl", '{"topic":"orderbook"}\n')
            result = validate_zip(path)
            self.assertEqual(result["member_count"], 1)
            self.assertEqual(result["members"][0]["name"], "sample.jsonl")
            self.assertGreater(result["members"][0]["uncompressed_bytes"], 0)

    def test_corrupt_archive_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.zip"
            path.write_bytes(b"not a zip archive")
            with self.assertRaises(zipfile.BadZipFile):
                validate_zip(path)


if __name__ == "__main__":
    unittest.main()
