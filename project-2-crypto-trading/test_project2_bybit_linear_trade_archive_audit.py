"""Synthetic tests for the Project 2 cycle-271 public trade archive audit."""

import csv
import gzip
import hashlib
import io
import unittest
from decimal import Decimal

from project2_bybit_linear_trade_archive_audit import (
    EXPECTED_COLUMNS,
    TRAINING_DATES,
    analyze_trade_csv,
    archive_specs,
    inspect_archive,
)


def csv_text(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=EXPECTED_COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def trade_row(timestamp, *, symbol="BTCUSDT", side="Buy", size="0.01", price="90000", rpi="0"):
    return {
        "timestamp": timestamp,
        "symbol": symbol,
        "side": side,
        "size": size,
        "price": price,
        "tickDirection": "PlusTick",
        "trdMatchID": "match-" + timestamp,
        "grossValue": "900",
        "homeNotional": "0.01",
        "foreignNotional": "900",
        "RPI": rpi,
    }


class PublicTradeArchiveAuditTests(unittest.TestCase):
    def test_archive_specs_are_exactly_eight_allowlisted_training_files(self):
        specs = archive_specs()
        self.assertEqual(len(specs), 8)
        self.assertEqual({item["symbol"] for item in specs}, {"BTCUSDT", "SOLUSDT"})
        self.assertEqual({item["date"] for item in specs}, set(TRAINING_DATES))
        self.assertTrue(all(item["url"].endswith(
            f"/{item['symbol']}{item['date']}.csv.gz"
        ) for item in specs))

    def test_decimal_timestamps_source_order_and_rpi_counts_are_reported(self):
        rows = [
            trade_row("1798243200.125", side="Buy", rpi="0"),
            trade_row("1798243200.125", side="Sell", rpi="1"),
            trade_row("1798243201.375", side="Buy", rpi="0"),
        ]
        report = analyze_trade_csv(
            io.StringIO(csv_text(rows), newline=""), "BTCUSDT", "2026-12-26"
        )
        self.assertEqual(report["records"], 3)
        self.assertEqual(report["buy_taker_records"], 2)
        self.assertEqual(report["sell_taker_records"], 1)
        self.assertEqual(report["rpi_trade_records"], 1)
        self.assertEqual(report["non_rpi_trade_records"], 2)
        self.assertEqual(report["max_timestamp_fraction_digits"], 3)
        self.assertEqual(report["equal_adjacent_timestamps"], 1)
        self.assertEqual(report["increasing_adjacent_timestamps"], 1)
        self.assertEqual(report["decreasing_adjacent_timestamps"], 0)
        self.assertEqual(
            Decimal(report["min_timestamp_seconds"]), Decimal("1798243200.125")
        )

    def test_newest_first_order_is_measured_not_rejected(self):
        rows = [
            trade_row("1798243200.900"),
            trade_row("1798243200.500"),
            trade_row("1798243200.100"),
        ]
        report = analyze_trade_csv(
            io.StringIO(csv_text(rows), newline=""), "BTCUSDT", "2026-12-26"
        )
        self.assertEqual(report["decreasing_adjacent_timestamps"], 2)
        self.assertEqual(report["increasing_adjacent_timestamps"], 0)

    def test_rejects_header_symbol_side_nonpositive_values_and_invalid_rpi(self):
        valid = csv_text([trade_row("1798243200.125")])
        with self.assertRaisesRegex(ValueError, "header_mismatch"):
            analyze_trade_csv(io.StringIO(valid.replace("timestamp,", "time,")), "BTCUSDT", "2026-12-26")
        with self.assertRaisesRegex(ValueError, "symbol_mismatch"):
            analyze_trade_csv(io.StringIO(csv_text([trade_row("1798243200.125", symbol="SOLUSDT")])), "BTCUSDT", "2026-12-26")
        with self.assertRaisesRegex(ValueError, "taker_side"):
            analyze_trade_csv(io.StringIO(csv_text([trade_row("1798243200.125", side="Unknown")])), "BTCUSDT", "2026-12-26")
        with self.assertRaisesRegex(ValueError, "price"):
            analyze_trade_csv(io.StringIO(csv_text([trade_row("1798243200.125", price="0")])), "BTCUSDT", "2026-12-26")
        with self.assertRaisesRegex(ValueError, "invalid_rpi_flag"):
            analyze_trade_csv(io.StringIO(csv_text([trade_row("1798243200.125", rpi="true")])), "BTCUSDT", "2026-12-26")

    def test_rejects_out_of_day_timestamps_and_unapproved_dates(self):
        with self.assertRaisesRegex(ValueError, "outside_utc_day"):
            analyze_trade_csv(
                io.StringIO(csv_text([trade_row("1798416000.000")])),
                "BTCUSDT", "2026-12-26",
            )
        with self.assertRaisesRegex(ValueError, "outside_training_allowlist"):
            analyze_trade_csv(
                io.StringIO(csv_text([trade_row("1798243200.125")])),
                "BTCUSDT", "2026-12-30",
            )

    def test_streams_gzip_and_reports_compressed_archive_digest(self):
        payload = gzip.compress(csv_text([trade_row("1798243200.125")]).encode())
        class FakeResponse(io.BytesIO):
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, *args):
                self.close()

        spec = archive_specs()[0]
        report = inspect_archive(
            spec,
            opener=lambda request, timeout: FakeResponse(payload),
        )
        self.assertEqual(report["records"], 1)
        self.assertEqual(report["non_rpi_trade_records"], 1)
        self.assertEqual(report["rpi_trade_records"], 0)
        self.assertEqual(report["archive_bytes"], len(payload))
        self.assertEqual(report["archive_sha256"], hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    unittest.main()
