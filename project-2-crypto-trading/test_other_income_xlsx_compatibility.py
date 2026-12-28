from __future__ import annotations

import csv
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

from other_income_csv_pilot_demo import INPUT_FIELDS, export_xlsx, process_csv


class LibreOfficeXlsxRoundTripTests(unittest.TestCase):
    def test_untrusted_text_stays_text_after_libreoffice_save_and_reopen(self):
        soffice = shutil.which("soffice")
        self.assertIsNotNone(soffice, "LibreOffice must be installed for this acceptance test")

        dangerous_text = [
            "=1+1",
            "+1+1",
            "-1+1",
            "@SUM(1,1)",
            "\t=1+1",
            "\r=1+1",
            "\n=1+1",
            "＝1+1",
            "＋1+1",
            "－1+1",
            "＠SUM(1,1)",
            " =1+1",
            '=HYPERLINK("https://example.invalid","click")',
            'text","=1+1',
        ]

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "synthetic.csv"
            with source.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=INPUT_FIELDS)
                writer.writeheader()
                for index, description in enumerate(dangerous_text, start=1):
                    writer.writerow({
                        "datum": "2026-11-01",
                        "oznaka_naloga": f"N-{index:03d}",
                        "kategorija": "synthetic",
                        "opis": description,
                        "iznos_eur": "1.25",
                    })

            cleaned = root / "cleaned.csv"
            summary = root / "summary.csv"
            process_csv(source, cleaned, summary)
            original = root / "report.xlsx"
            export_xlsx(cleaned, summary, original)

            opened = load_workbook(original, data_only=False)
            sheet = opened["Ocisceno"]
            self.assertEqual(sheet.max_row, len(dangerous_text) + 1)
            for row_number, expected in enumerate(dangerous_text, start=2):
                cell = sheet.cell(row=row_number, column=5)
                self.assertEqual(cell.value, expected.strip())
                self.assertEqual(cell.data_type, "s")
                self.assertNotEqual(cell.data_type, "f")
                amount = sheet.cell(row=row_number, column=6)
                self.assertEqual(amount.data_type, "n")
                self.assertEqual(amount.value, 1.25)

            roundtrip_dir = root / "roundtrip"
            restored_dir = root / "restored"
            roundtrip_dir.mkdir()
            restored_dir.mkdir()
            first = subprocess.run(
                [soffice, "--headless", "--convert-to", "ods", "--outdir",
                 str(roundtrip_dir), str(original)],
                capture_output=True, text=True, timeout=120, check=False,
            )
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            intermediate = roundtrip_dir / "report.ods"
            self.assertTrue(intermediate.is_file(), first.stdout + first.stderr)

            second = subprocess.run(
                [soffice, "--headless", "--convert-to", "xlsx", "--outdir",
                 str(restored_dir), str(intermediate)],
                capture_output=True, text=True, timeout=120, check=False,
            )
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            restored = restored_dir / "report.xlsx"
            self.assertTrue(restored.is_file(), second.stdout + second.stderr)

            workbook = load_workbook(restored, data_only=False)
            sheet = workbook["Ocisceno"]
            for row_number, expected in enumerate(dangerous_text, start=2):
                cell = sheet.cell(row=row_number, column=5)
                self.assertEqual(cell.value, expected.strip())
                self.assertEqual(cell.data_type, "s")
                self.assertNotEqual(cell.data_type, "f")
                amount = sheet.cell(row=row_number, column=6)
                self.assertEqual(amount.data_type, "n")
                self.assertEqual(amount.value, 1.25)

            summary_sheet = workbook["Sazetak"]
            self.assertEqual(summary_sheet.max_row, 2)
            self.assertEqual(summary_sheet["A2"].value, "2026-11")
            self.assertEqual(summary_sheet["B2"].data_type, "n")
            self.assertEqual(summary_sheet["B2"].value, len(dangerous_text))
            self.assertEqual(summary_sheet["C2"].data_type, "n")
            self.assertEqual(summary_sheet["C2"].value, 1.25 * len(dangerous_text))


    def test_all_untrusted_text_columns_stay_text_after_libreoffice_round_trip(self):
        soffice = shutil.which("soffice")
        self.assertIsNotNone(soffice, "LibreOffice must be installed for this acceptance test")

        dangerous_values = [
            "=1+1",
            "+1+1",
            "-1+1",
            "@SUM(1,1)",
            "\\t=1+1",
            "\\r=1+1",
            "\\n=1+1",
            "＝1+1",
            "＋1+1",
            "－1+1",
            "＠SUM(1,1)",
            " =1+1",
            '=HYPERLINK("https://example.invalid","click")',
            'text","=HYPERLINK("https://example.invalid","click")',
        ]
        text_fields = ("datum", "oznaka_naloga", "kategorija", "opis")

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "all_text_columns.csv"
            expected_rows = []
            with source.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=INPUT_FIELDS)
                writer.writeheader()
                for field in text_fields:
                    for index, value in enumerate(dangerous_values, start=1):
                        row_number = len(expected_rows) + 1
                        row = {
                            "datum": "2026-11-01",
                            "oznaka_naloga": f"N-{row_number:03d}",
                            "kategorija": f"category-{row_number:03d}",
                            "opis": f"description-{row_number:03d}",
                            "iznos_eur": "2.50",
                        }
                        row[field] = value
                        writer.writerow(row)
                        expected_rows.append((field, value.strip(), row_number))

            cleaned = root / "cleaned.csv"
            summary = root / "summary.csv"
            process_csv(source, cleaned, summary)
            original = root / "all_text_columns.xlsx"
            export_xlsx(cleaned, summary, original)

            def assert_text_cells(workbook):
                sheet = workbook["Ocisceno"]
                headers = {cell.value: cell.column for cell in sheet[1]}
                for field in (*text_fields, "status"):
                    column = headers[field]
                    for row_number in range(2, sheet.max_row + 1):
                        cell = sheet.cell(row=row_number, column=column)
                        self.assertIsInstance(cell.value, str, f"{field} row {row_number}")
                        self.assertEqual(cell.data_type, "s", f"{field} row {row_number}")
                        self.assertNotEqual(cell.data_type, "f", f"{field} row {row_number}")
                for field, expected, index in expected_rows:
                    cell = sheet.cell(row=index + 1, column=headers[field])
                    self.assertEqual(cell.value, expected, f"{field} row {index + 1}")

            assert_text_cells(load_workbook(original, data_only=False))

            roundtrip_dir = root / "roundtrip"
            restored_dir = root / "restored"
            roundtrip_dir.mkdir()
            restored_dir.mkdir()
            first = subprocess.run(
                [soffice, "--headless", "--convert-to", "ods", "--outdir",
                 str(roundtrip_dir), str(original)],
                capture_output=True, text=True, timeout=120, check=False,
            )
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            intermediate = roundtrip_dir / "all_text_columns.ods"
            self.assertTrue(intermediate.is_file(), first.stdout + first.stderr)

            second = subprocess.run(
                [soffice, "--headless", "--convert-to", "xlsx", "--outdir",
                 str(restored_dir), str(intermediate)],
                capture_output=True, text=True, timeout=120, check=False,
            )
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            restored = restored_dir / "all_text_columns.xlsx"
            self.assertTrue(restored.is_file(), second.stdout + second.stderr)
            assert_text_cells(load_workbook(restored, data_only=False))


if __name__ == "__main__":
    unittest.main()
