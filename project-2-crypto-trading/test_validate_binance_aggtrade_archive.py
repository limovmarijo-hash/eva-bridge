import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from validate_binance_aggtrade_archive import validate_archive


class ValidateBinanceAggTradeArchiveTests(unittest.TestCase):
    def make_archive(self, root, rows):
        csv_text = "\n".join(",".join(row) for row in rows) + "\n"
        zip_path = root / "BTCUSDT-aggTrades-2026-12-26.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("BTCUSDT-aggTrades-2026-12-26.csv", csv_text)
        checksum_path = root / (zip_path.name + ".CHECKSUM")
        checksum_path.write_text(
            hashlib.sha256(zip_path.read_bytes()).hexdigest() + "  " + zip_path.name + "\n",
            encoding="ascii",
        )
        return zip_path, checksum_path

    def test_validates_checksum_verified_seven_column_um_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rows = [
                ["agg_trade_id", "price", "quantity", "first_trade_id", "last_trade_id", "transact_time", "is_buyer_maker"],
                ["10", "100.0", "0.5", "20", "20", "1760000000000", "false"],
                ["11", "100.1", "0.25", "21", "21", "1760000000001", "true"],
            ]
            zip_path, checksum_path = self.make_archive(root, rows)
            result = validate_archive(zip_path, checksum_path, market_type="um", timestamp_unit="ms")
            self.assertEqual(result["record_count"], 2)
            self.assertEqual(result["header_rows"], 1)
            self.assertEqual(result["first_aggregate_id"], 10)
            self.assertEqual(result["last_aggregate_id"], 11)
            self.assertEqual(result["first_timestamp_us"], 1_760_000_000_000_000)
            self.assertEqual(result["last_timestamp_us"], 1_760_000_000_001_000)

    def test_rejects_um_rest_eight_field_row(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            row = ["10", "100.0", "0.5", "0.49", "20", "20", "1760000000000", "false"]
            zip_path, checksum_path = self.make_archive(root, [row])
            with self.assertRaisesRegex(ValueError, "exactly 7"):
                validate_archive(zip_path, checksum_path, market_type="um", timestamp_unit="ms")

    def test_rejects_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            zip_path, checksum_path = self.make_archive(
                root, [["10", "100.0", "0.5", "20", "20", "1760000000000", "false"]]
            )
            checksum_path.write_text("0" * 64 + "  " + zip_path.name + "\n", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                validate_archive(zip_path, checksum_path, market_type="um", timestamp_unit="ms")

    def test_rejects_nonmonotonic_aggregate_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rows = [
                ["10", "100.0", "0.5", "20", "20", "1760000000000", "false"],
                ["9", "100.1", "0.25", "21", "21", "1760000000001", "true"],
            ]
            zip_path, checksum_path = self.make_archive(root, rows)
            with self.assertRaisesRegex(ValueError, "strictly increasing"):
                validate_archive(zip_path, checksum_path, market_type="um", timestamp_unit="ms")

    def test_rejects_empty_archive_csv(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            zip_path, checksum_path = self.make_archive(root, [["agg_trade_id", "price"]])
            with self.assertRaisesRegex(ValueError, "header"):
                validate_archive(zip_path, checksum_path, market_type="um", timestamp_unit="ms")


if __name__ == "__main__":
    unittest.main()
