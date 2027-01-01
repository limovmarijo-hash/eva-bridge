"""Offline integrity tests for the Binance USD-M archive acquisition utility."""

import hashlib
import io
import zipfile
import unittest
from datetime import datetime, timezone

from acquire_binance_um_aggtrades import validate_archive_bytes


class BinanceArchiveValidationTests(unittest.TestCase):
    def day_start_ms(self):
        day = datetime(2026, 12, 30, tzinfo=timezone.utc)
        return int(day.timestamp() * 1000)

    def archive(self, rows, *, members=None):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            if members is None:
                zf.writestr(
                    "BTCUSDT-aggTrades-2026-12-30.csv",
                    "\n".join(",".join(row) for row in rows) + "\n",
                )
            else:
                for name, content in members:
                    zf.writestr(name, content)
        return payload.getvalue()

    def checksum(self, payload):
        return f"{hashlib.sha256(payload).hexdigest()}  BTCUSDT-aggTrades-2026-12-30.zip\n"

    def valid_rows(self):
        start = self.day_start_ms()
        return [
            ["1", "90000.0", "0.01", "10", "10", str(start + 1), "false"],
            ["2", "90001.0", "0.02", "12", "13", str(start + 2), "true"],
        ]

    def validate(self, payload, checksum=None):
        return validate_archive_bytes(
            payload,
            self.checksum(payload) if checksum is None else checksum,
            expected_filename="BTCUSDT-aggTrades-2026-12-30.zip",
            symbol="BTCUSDT",
            date="2026-12-30",
        )

    def test_valid_archive_and_checksum_produce_provenance(self):
        payload = self.archive(self.valid_rows())
        result = self.validate(payload)
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(result["schema"], "aggTrades-7-columns")
        self.assertFalse(result["header_present"])
        self.assertEqual(result["market"], "BINANCE_USDM")
        self.assertEqual(result["first_aggregate_trade_id"], 1)
        self.assertEqual(result["last_aggregate_trade_id"], 2)
        self.assertEqual(result["archive_sha256"], hashlib.sha256(payload).hexdigest())

    def test_exact_optional_header_is_accepted_and_recorded(self):
        header = [
            "agg_trade_id", "price", "quantity", "first_trade_id",
            "last_trade_id", "transact_time", "is_buyer_maker",
        ]
        payload = self.archive([header] + self.valid_rows())
        result = self.validate(payload)
        self.assertEqual(result["row_count"], 2)
        self.assertTrue(result["header_present"])

    def test_unrecognized_header_is_rejected(self):
        header = [
            "agg_trade_id", "price", "quantity", "first_trade_id",
            "last_trade_id", "transact_time", "is_best_match",
        ]
        payload = self.archive([header] + self.valid_rows())
        with self.assertRaisesRegex(ValueError, "unexpected USD-M aggTrades CSV header"):
            self.validate(payload)

    def test_checksum_mismatch_rejected(self):
        payload = self.archive(self.valid_rows())
        wrong = "0" * 64 + "  BTCUSDT-aggTrades-2026-12-30.zip\n"
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.validate(payload, wrong)

    def test_checksum_filename_mismatch_rejected(self):
        payload = self.archive(self.valid_rows())
        wrong = hashlib.sha256(payload).hexdigest() + "  OTHER.zip\n"
        with self.assertRaisesRegex(ValueError, "different archive"):
            self.validate(payload, wrong)

    def test_overlapping_underlying_trade_ranges_rejected(self):
        rows = self.valid_rows()
        rows[1][3] = "10"
        payload = self.archive(rows)
        with self.assertRaisesRegex(ValueError, "overlaps"):
            self.validate(payload)

    def test_nonchronological_timestamp_rejected(self):
        rows = self.valid_rows()
        rows[1][5] = str(self.day_start_ms())
        payload = self.archive(rows)
        with self.assertRaisesRegex(ValueError, "chronological"):
            self.validate(payload)

    def test_timestamp_outside_requested_utc_day_rejected(self):
        rows = self.valid_rows()
        rows[1][5] = str(self.day_start_ms() + 86_400_000)
        payload = self.archive(rows)
        with self.assertRaisesRegex(ValueError, "outside"):
            self.validate(payload)

    def test_spot_eight_column_schema_rejected(self):
        rows = self.valid_rows()
        rows[0].append("true")
        payload = self.archive(rows)
        with self.assertRaisesRegex(ValueError, "exactly seven"):
            self.validate(payload)

    def test_archive_must_contain_exactly_one_csv_member(self):
        payload = self.archive([], members=[
            ("one.csv", "1,1,1,1,1,1798588800001,false\n"),
            ("two.csv", "2,1,1,2,2,1798588800002,false\n"),
        ])
        with self.assertRaisesRegex(ValueError, "exactly one CSV"):
            self.validate(payload)

    def test_corrupt_zip_rejected(self):
        with self.assertRaises(zipfile.BadZipFile):
            self.validate(b"not a zip archive")


if __name__ == "__main__":
    unittest.main()
