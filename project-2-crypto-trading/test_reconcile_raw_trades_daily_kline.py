from __future__ import annotations

import csv
import datetime as dt
import hashlib
import os
import subprocess
import tempfile
import unittest
import zipfile
from decimal import getcontext, localcontext
from pathlib import Path

from reconcile_raw_trades_daily_kline import (
    ArchiveValidationError,
    KLINE_HEADER,
    RAW_HEADER,
    read_daily_kline,
    reconcile,
    summarize_raw_trades,
    write_report_exclusive,
)

DAY = "2026-12-22"
START_MS = int(dt.datetime.fromisoformat(DAY).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def write_zip(path: Path, member_name: str, rows: list[list[str]]) -> Path:
    source = path.with_suffix(".csv")
    with source.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerows(rows)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(source, arcname=member_name)
    source.unlink()
    checksum = Path(str(path) + ".CHECKSUM")
    checksum.write_text(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + path.name + "\n", encoding="utf-8")
    return checksum


def raw_rows(trades: list[tuple[int, int, str, str, str]]) -> list[list[str]]:
    return [RAW_HEADER] + [
        [str(trade_id), "10", qty, quote, str(START_MS + offset), maker]
        for trade_id, offset, qty, quote, maker in trades
    ]


def kline_rows(*, base="9", quote="101", count="3", taker_base="7", taker_quote="81") -> list[list[str]]:
    return [
        KLINE_HEADER,
        [
            str(START_MS), "10", "12", "10", "12", base,
            str(START_MS + 86_399_999), quote, count, taker_base, taker_quote, "0",
        ],
    ]


class RawTradesDailyKlineTests(unittest.TestCase):
    def make_inputs(self, root: Path, *, trades=None, kline=None):
        raw_path = root / "BTCUSDT-trades-2026-12-22.zip"
        kline_path = root / "BTCUSDT-1d-2026-12-22.zip"
        raw_sidecar = write_zip(
            raw_path,
            "BTCUSDT-trades-2026-12-22.csv",
            raw_rows(trades or [
                (1, 1000, "2", "20", "true"),
                (2, 2000, "3", "33", "false"),
                (3, 3000, "4", "48", "false"),
            ]),
        )
        kline_sidecar = write_zip(
            kline_path,
            "BTCUSDT-1d-2026-12-22.csv",
            kline or kline_rows(),
        )
        return raw_path, raw_sidecar, kline_path, kline_sidecar

    def test_report_writer_creates_new_report_exclusively(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "report.json"
            write_report_exclusive(output, {"status": "REVIEW_REQUIRED"})
            self.assertEqual(
                output.read_text(encoding="utf-8"),
                '{\n  "status": "REVIEW_REQUIRED"\n}\n',
            )

    def test_report_writer_preserves_existing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "report.json"
            output.write_text("original\n", encoding="utf-8")
            with self.assertRaisesRegex(FileExistsError, "OUTPUT_ALREADY_EXISTS"):
                write_report_exclusive(output, {"status": "VOLUME_RECONCILED"})
            self.assertEqual(output.read_text(encoding="utf-8"), "original\n")

    def test_report_writer_rejects_dangling_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "report.json"
            target = root / "outside.json"
            try:
                output.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("file symlinks are unavailable on this host")
            with self.assertRaisesRegex(FileExistsError, "OUTPUT_ALREADY_EXISTS"):
                write_report_exclusive(output, {"status": "VOLUME_RECONCILED"})
            self.assertTrue(output.is_symlink())
            self.assertFalse(target.exists())

    def test_report_writer_rejects_symlinked_parent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target_parent = root / "target"
            target_parent.mkdir()
            linked_parent = root / "linked"
            try:
                linked_parent.symlink_to(target_parent, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are unavailable on this host")
            with self.assertRaisesRegex(ArchiveValidationError, "OUTPUT_PARENT_LINK_REJECTED"):
                write_report_exclusive(linked_parent / "report.json", {"status": "REVIEW_REQUIRED"})
            self.assertFalse((target_parent / "report.json").exists())

    def test_report_writer_rejects_traversal_after_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            actual_parent = root / "actual"
            linked_target = actual_parent / "child"
            unexpected_parent = actual_parent / "victim"
            linked_target.mkdir(parents=True)
            unexpected_parent.mkdir()
            linked_parent = root / "linked"
            try:
                linked_parent.symlink_to(linked_target, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are unavailable on this host")
            output = linked_parent / ".." / "victim" / "report.json"
            with self.assertRaisesRegex(
                ArchiveValidationError, "OUTPUT_PARENT_PATH_TRAVERSAL_REJECTED"
            ):
                write_report_exclusive(output, {"status": "REVIEW_REQUIRED"})
            self.assertFalse((unexpected_parent / "report.json").exists())

    def test_report_writer_rejects_windows_junctioned_parent(self):
        if os.name != "nt":
            self.skipTest("Windows junction behavior is tested on Windows only")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target_parent = root / "target"
            target_parent.mkdir()
            linked_parent = root / "junction"
            command = (
                "$ErrorActionPreference = 'Stop'; "
                + f"New-Item -ItemType Junction -Path '{linked_parent}' "
                + f"-Target '{target_parent}' | Out-Null"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not linked_parent.exists():
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")

            with self.assertRaisesRegex(ArchiveValidationError, "OUTPUT_PARENT_LINK_REJECTED"):
                write_report_exclusive(
                    linked_parent / "report.json",
                    {"status": "REVIEW_REQUIRED"},
                )
            self.assertFalse((target_parent / "report.json").exists())

    def test_reconcile_rejects_mismatched_archive_symbols(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = list(self.make_inputs(Path(temp)))
            wrong_archive = paths[2].with_name("SOLUSDT-1d-2026-12-22.zip")
            wrong_sidecar = Path(str(wrong_archive) + ".CHECKSUM")
            paths[2].rename(wrong_archive)
            paths[3].rename(wrong_sidecar)
            paths[2], paths[3] = wrong_archive, wrong_sidecar
            with self.assertRaisesRegex(ArchiveValidationError, "ARCHIVE_SYMBOL_MISMATCH"):
                reconcile(*paths, DAY)

    def test_reconcile_rejects_archive_for_different_utc_day(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = list(self.make_inputs(Path(temp)))
            wrong_archive = paths[0].with_name("BTCUSDT-trades-2026-12-23.zip")
            wrong_sidecar = Path(str(wrong_archive) + ".CHECKSUM")
            paths[0].rename(wrong_archive)
            paths[1].rename(wrong_sidecar)
            paths[0], paths[1] = wrong_archive, wrong_sidecar
            with self.assertRaisesRegex(ArchiveValidationError, "RAW_ARCHIVE_IDENTITY_MISMATCH"):
                reconcile(*paths, DAY)

    def test_rejects_zip_member_name_not_matching_archive_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "BTCUSDT-trades-2026-12-22.zip"
            sidecar = write_zip(
                archive, "different-symbol-trades.csv",
                raw_rows([
                    (1, 1000, "2", "20", "true"),
                    (2, 2000, "3", "33", "false"),
                    (3, 3000, "4", "48", "false"),
                ]),
            )
            with self.assertRaisesRegex(
                ArchiveValidationError, "RAW_ARCHIVE_MEMBER_IDENTITY_MISMATCH"
            ):
                summarize_raw_trades(archive, sidecar, DAY, expected_symbol="BTCUSDT")

    def test_rejects_kline_zip_member_not_matching_archive_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "BTCUSDT-1d-2026-12-22.zip"
            sidecar = write_zip(
                archive,
                "different-symbol-1d-2026-12-22.csv",
                kline_rows(),
            )
            with self.assertRaisesRegex(
                ArchiveValidationError, "KLINE_ARCHIVE_MEMBER_IDENTITY_MISMATCH"
            ):
                read_daily_kline(archive, sidecar, DAY, expected_symbol="BTCUSDT")

    def test_raw_parser_rejects_archive_symbol_different_from_expected_symbol(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "BTCUSDT-trades-2026-12-22.zip"
            sidecar = write_zip(
                archive,
                "BTCUSDT-trades-2026-12-22.csv",
                raw_rows([(1, 1000, "2", "20", "false")]),
            )
            renamed = root / "SOLUSDT-trades-2026-12-22.zip"
            renamed_sidecar = Path(str(renamed) + ".CHECKSUM")
            archive.rename(renamed)
            sidecar.rename(renamed_sidecar)
            with self.assertRaisesRegex(
                ArchiveValidationError, "RAW_ARCHIVE_SYMBOL_MISMATCH"
            ):
                summarize_raw_trades(renamed, renamed_sidecar, DAY, expected_symbol="BTCUSDT")

    def test_kline_parser_rejects_archive_symbol_different_from_expected_symbol(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "BTCUSDT-1d-2026-12-22.zip"
            sidecar = write_zip(
                archive,
                "BTCUSDT-1d-2026-12-22.csv",
                kline_rows(),
            )
            renamed = root / "SOLUSDT-1d-2026-12-22.zip"
            renamed_sidecar = Path(str(renamed) + ".CHECKSUM")
            archive.rename(renamed)
            sidecar.rename(renamed_sidecar)
            with self.assertRaisesRegex(
                ArchiveValidationError, "KLINE_ARCHIVE_SYMBOL_MISMATCH"
            ):
                read_daily_kline(renamed, renamed_sidecar, DAY, expected_symbol="BTCUSDT")

    def test_exact_raw_trade_and_kline_reconciliation(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = self.make_inputs(Path(temp))
            report = reconcile(*paths, DAY)
            self.assertEqual(report["status"], "VOLUME_RECONCILED")
            self.assertEqual(report["raw_trade_count"], 3)
            self.assertEqual(report["kline_trade_count"], 3)
            self.assertEqual(report["total_base_qty"], 9)
            self.assertEqual(report["total_quote_qty"], 101)
            self.assertEqual(report["taker_buy_base_qty"], 7)
            self.assertEqual(report["taker_buy_quote_qty"], 81)
            self.assertEqual(report["trade_count_difference"], 0)

    def test_large_decimal_trade_aggregates_remain_exact_beyond_default_context(self):
        amount = "999999999999999999999999999999.99"
        expected = "1999999999999999999999999999999.98"
        trades = [
            (1, 1000, amount, amount, "false"),
            (2, 2000, amount, amount, "false"),
        ]
        kline = kline_rows(
            base=expected, quote=expected, count="2",
            taker_base=expected, taker_quote=expected,
        )
        with tempfile.TemporaryDirectory() as temp:
            report = reconcile(*self.make_inputs(Path(temp), trades=trades, kline=kline), DAY)
            self.assertEqual(report["status"], "VOLUME_RECONCILED")
            self.assertEqual(str(report["total_base_qty"]), expected)
            self.assertEqual(str(report["total_quote_qty"]), expected)
            self.assertEqual(str(report["taker_buy_base_qty"]), expected)
            self.assertEqual(str(report["taker_buy_quote_qty"]), expected)
            self.assertEqual(report["base_volume_difference"], "0.00")
            self.assertEqual(report["quote_volume_difference"], "0.00")
            self.assertEqual(report["taker_buy_base_difference"], "0.00")
            self.assertEqual(report["taker_buy_quote_difference"], "0.00")

            one_cent_higher = "1999999999999999999999999999999.99"
            mismatched_kline = kline_rows(
                base=one_cent_higher, quote=expected, count="2",
                taker_base=expected, taker_quote=expected,
            )
            with tempfile.TemporaryDirectory() as mismatch_temp:
                mismatch = reconcile(
                    *self.make_inputs(Path(mismatch_temp), trades=trades, kline=mismatched_kline),
                    DAY,
                )
            self.assertEqual(mismatch["status"], "REVIEW_REQUIRED")
            self.assertEqual(mismatch["base_volume_difference"], "0.01")

    def test_volume_difference_is_review_required_not_silently_adjusted(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = self.make_inputs(Path(temp), kline=kline_rows(base="9.1"))
            report = reconcile(*paths, DAY)
            self.assertEqual(report["status"], "REVIEW_REQUIRED")
            self.assertEqual(report["base_volume_difference"], "0.1")

    def test_trade_count_difference_is_review_required(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = self.make_inputs(Path(temp), kline=kline_rows(count="4"))
            report = reconcile(*paths, DAY)
            self.assertEqual(report["status"], "REVIEW_REQUIRED")
            self.assertEqual(report["trade_count_difference"], 1)

    def test_rejects_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = list(self.make_inputs(Path(temp)))
            paths[1].write_text("0" * 64, encoding="utf-8")
            with self.assertRaisesRegex(ArchiveValidationError, "RAW_CHECKSUM_MISMATCH"):
                summarize_raw_trades(paths[0], paths[1], DAY)

    def test_rejects_non_increasing_trade_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            trades = [
                (1, 1000, "2", "20", "true"),
                (1, 2000, "3", "33", "false"),
            ]
            raw_path = Path(temp) / "raw.zip"
            sidecar = write_zip(raw_path, "raw.csv", raw_rows(trades))
            with self.assertRaisesRegex(ArchiveValidationError, "RAW_TRADE_ID_NOT_STRICTLY_INCREASING"):
                summarize_raw_trades(raw_path, sidecar, DAY)

    def test_rejects_non_monotonic_timestamps(self):
        with tempfile.TemporaryDirectory() as temp:
            trades = [
                (1, 2000, "2", "20", "true"),
                (2, 1000, "3", "33", "false"),
            ]
            raw_path = Path(temp) / "raw.zip"
            sidecar = write_zip(raw_path, "raw.csv", raw_rows(trades))
            with self.assertRaisesRegex(ArchiveValidationError, "RAW_TIMESTAMP_NOT_MONOTONIC"):
                summarize_raw_trades(raw_path, sidecar, DAY)

    def test_rejects_trade_outside_utc_day(self):
        with tempfile.TemporaryDirectory() as temp:
            rows = raw_rows([(1, 1000, "2", "20", "true")])
            rows[1][4] = str(START_MS + 86_400_000)
            raw_path = Path(temp) / "raw.zip"
            sidecar = write_zip(raw_path, "raw.csv", rows)
            with self.assertRaisesRegex(ArchiveValidationError, "RAW_TIMESTAMP_OUTSIDE_UTC_DAY"):
                summarize_raw_trades(raw_path, sidecar, DAY)

    def test_rejects_invalid_maker_flag(self):
        with tempfile.TemporaryDirectory() as temp:
            raw_path = Path(temp) / "raw.zip"
            sidecar = write_zip(
                raw_path, "raw.csv",
                raw_rows([(1, 1000, "2", "20", "yes")]),
            )
            with self.assertRaisesRegex(ArchiveValidationError, "RAW_INVALID_MAKER_FLAG"):
                summarize_raw_trades(raw_path, sidecar, DAY)

    def test_rejects_incomplete_daily_kline_close_time(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = list(self.make_inputs(Path(temp)))
            rows = kline_rows()
            rows[1][6] = str(START_MS + 86_399_998)
            paths[2].unlink()
            paths[3].unlink()
            paths[3] = write_zip(paths[2], "BTCUSDT-1d-2026-12-22.csv", rows)
            with self.assertRaisesRegex(ArchiveValidationError, "KLINE_UTC_DAY_BOUNDS"):
                reconcile(*paths, DAY)

    def test_rejects_kline_with_wrong_day(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = list(self.make_inputs(Path(temp)))
            rows = kline_rows()
            rows[1][0] = str(START_MS + 86_400_000)
            paths[2].unlink()
            paths[3].unlink()
            paths[3] = write_zip(paths[2], "BTCUSDT-1d-2026-12-22.csv", rows)
            with self.assertRaisesRegex(ArchiveValidationError, "KLINE_UTC_DAY_BOUNDS"):
                reconcile(*paths, DAY)




    def test_raw_parser_rejects_archive_day_different_from_requested_day(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "BTCUSDT-trades-2026-12-22.zip"
            sidecar = write_zip(
                archive,
                "BTCUSDT-trades-2026-12-22.csv",
                raw_rows([(1, 1000, "2", "20", "false")]),
            )
            renamed = root / "BTCUSDT-trades-2026-12-23.zip"
            renamed_sidecar = Path(str(renamed) + ".CHECKSUM")
            archive.rename(renamed)
            sidecar.rename(renamed_sidecar)
            with self.assertRaisesRegex(
                ArchiveValidationError, "RAW_ARCHIVE_IDENTITY_MISMATCH"
            ):
                summarize_raw_trades(renamed, renamed_sidecar, DAY, expected_symbol="BTCUSDT")

    def test_kline_parser_rejects_archive_day_different_from_requested_day(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "BTCUSDT-1d-2026-12-22.zip"
            sidecar = write_zip(archive, "BTCUSDT-1d-2026-12-22.csv", kline_rows())
            renamed = root / "BTCUSDT-1d-2026-12-23.zip"
            renamed_sidecar = Path(str(renamed) + ".CHECKSUM")
            archive.rename(renamed)
            sidecar.rename(renamed_sidecar)
            with self.assertRaisesRegex(
                ArchiveValidationError, "KLINE_ARCHIVE_IDENTITY_MISMATCH"
            ):
                read_daily_kline(renamed, renamed_sidecar, DAY, expected_symbol="BTCUSDT")

    def test_decimal_helpers_preserve_caller_context_precision(self):
        amount = "123456789012345678901234567890.123456789"
        expected = "246913578024691357802469135780.246913578"
        trades = [
            (1, 1000, amount, amount, "false"),
            (2, 2000, amount, amount, "false"),
        ]
        kline = kline_rows(
            base=expected, quote=expected, count="2",
            taker_base=expected, taker_quote=expected,
        )
        with tempfile.TemporaryDirectory() as temp:
            with localcontext() as context:
                context.prec = 9
                report = reconcile(
                    *self.make_inputs(Path(temp), trades=trades, kline=kline),
                    DAY,
                )
                self.assertEqual(getcontext().prec, 9)
                self.assertEqual(report["status"], "VOLUME_RECONCILED")
                self.assertEqual(str(report["total_base_qty"]), expected)
                self.assertEqual(str(report["total_quote_qty"]), expected)
                self.assertEqual(report["base_volume_difference"], "0E-9")
                self.assertEqual(report["quote_volume_difference"], "0E-9")


    def test_decimal_helpers_ignore_caller_exponent_bounds(self):
        amount = "1E+20"
        expected = "2E+20"
        trades = [
            (1, 1000, amount, amount, "false"),
            (2, 2000, amount, amount, "false"),
        ]
        kline = kline_rows(
            base=expected, quote=expected, count="2",
            taker_base=expected, taker_quote=expected,
        )
        with tempfile.TemporaryDirectory() as temp:
            with localcontext() as context:
                context.prec = 9
                context.Emax = 9
                context.Emin = -9
                report = reconcile(
                    *self.make_inputs(Path(temp), trades=trades, kline=kline),
                    DAY,
                )
                caller_context = getcontext()
                self.assertEqual(caller_context.prec, 9)
                self.assertEqual(caller_context.Emax, 9)
                self.assertEqual(caller_context.Emin, -9)
                self.assertEqual(report["status"], "VOLUME_RECONCILED")
                self.assertEqual(str(report["total_base_qty"]), expected)
                self.assertEqual(str(report["total_quote_qty"]), expected)

if __name__ == "__main__":
    unittest.main()
