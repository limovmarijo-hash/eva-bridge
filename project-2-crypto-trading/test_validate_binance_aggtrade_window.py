import csv
import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from validate_binance_aggtrade_window import validate_window


def write_archive(directory, symbol, day, rows):
    csv_buffer = io.StringIO(newline="")
    writer = csv.writer(csv_buffer)
    for agg_id, timestamp_ms in rows:
        writer.writerow([
            str(agg_id),
            "100.25",
            "0.5",
            str(agg_id * 10),
            str(agg_id * 10 + 1),
            str(timestamp_ms),
            "true",
        ])
    zip_name = f"{symbol}-aggTrades-{day}.zip"
    zip_path = Path(directory) / zip_name
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{symbol}-aggTrades-{day}.csv", csv_buffer.getvalue())
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    Path(str(zip_path) + ".CHECKSUM").write_text(
        f"{digest}  {zip_name}\n", encoding="ascii"
    )
    return zip_path


class AggTradeArchiveWindowTests(unittest.TestCase):
    def test_validates_cross_day_ids_timestamps_and_checksums(self):
        with tempfile.TemporaryDirectory() as directory:
            write_archive(directory, "BTCUSDT", "2026-11-27", [(10, 1000), (11, 2000)])
            write_archive(directory, "BTCUSDT", "2026-11-28", [(12, 3000), (13, 4000)])
            result = validate_window(
                directory,
                ["BTCUSDT"],
                start_date="2026-11-27",
                days=2,
                market_type="um",
                timestamp_unit="ms",
            )
            self.assertEqual(result["archive_count"], 2)
            self.assertEqual(result["record_count"], 4)
            self.assertEqual(result["symbols"]["BTCUSDT"]["first_aggregate_id"], 10)
            self.assertEqual(result["symbols"]["BTCUSDT"]["last_aggregate_id"], 13)
            self.assertEqual(result["symbols"]["BTCUSDT"]["first_timestamp_us"], 1_000_000)
            self.assertEqual(result["symbols"]["BTCUSDT"]["last_timestamp_us"], 4_000_000)

    def test_rejects_duplicate_aggregate_id_across_days(self):
        with tempfile.TemporaryDirectory() as directory:
            write_archive(directory, "BTCUSDT", "2026-11-27", [(10, 1000), (11, 2000)])
            write_archive(directory, "BTCUSDT", "2026-11-28", [(11, 3000), (12, 4000)])
            with self.assertRaisesRegex(ValueError, "IDs do not increase"):
                validate_window(
                    directory, ["BTCUSDT"], start_date="2026-11-27", days=2,
                    market_type="um", timestamp_unit="ms",
                )

    def test_rejects_backwards_timestamp_across_days(self):
        with tempfile.TemporaryDirectory() as directory:
            write_archive(directory, "BTCUSDT", "2026-11-27", [(10, 1000), (11, 2000)])
            write_archive(directory, "BTCUSDT", "2026-11-28", [(12, 1500), (13, 3000)])
            with self.assertRaisesRegex(ValueError, "timestamps move backwards"):
                validate_window(
                    directory, ["BTCUSDT"], start_date="2026-11-27", days=2,
                    market_type="um", timestamp_unit="ms",
                )

    def test_rejects_missing_daily_archive_instead_of_accepting_partial_window(self):
        with tempfile.TemporaryDirectory() as directory:
            write_archive(directory, "BTCUSDT", "2026-11-27", [(10, 1000)])
            with self.assertRaises(FileNotFoundError):
                validate_window(
                    directory, ["BTCUSDT"], start_date="2026-11-27", days=2,
                    market_type="um", timestamp_unit="ms",
                )

    def test_rejects_invalid_window_or_duplicate_symbols(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "days"):
                validate_window(
                    directory, ["BTCUSDT"], start_date="2026-11-27", days=0,
                    market_type="um", timestamp_unit="ms",
                )
            with self.assertRaisesRegex(ValueError, "unique"):
                validate_window(
                    directory, ["BTCUSDT", "BTCUSDT"], start_date="2026-11-27", days=1,
                    market_type="um", timestamp_unit="ms",
                )


if __name__ == "__main__":
    unittest.main()
