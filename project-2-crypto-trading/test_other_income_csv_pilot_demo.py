import csv
import tempfile
import unittest
from pathlib import Path

from other_income_csv_pilot_demo import (
    INPUT_FIELDS,
    export_xlsx,
    process_csv,
    run_demo,
)

try:
    from openpyxl import load_workbook
except ImportError:
    load_workbook = None


class SyntheticCsvPilotTests(unittest.TestCase):
    def test_demo_flags_duplicate_blank_amount_and_invalid_date(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            result = run_demo(output)

            self.assertEqual(result, {
                "ukupno_redova": 6,
                "oznaceno_za_provjeru": 3,
                "ukljuceno_u_sazetak": 3,
            })

            with (output / "izlaz_ocisceno.csv").open(encoding="utf-8-sig", newline="") as handle:
                cleaned = list(csv.DictReader(handle))
            self.assertEqual(cleaned[0]["status"], "OK")
            self.assertEqual(cleaned[1]["status"], "MOGUCI_DUPLIKAT")
            self.assertEqual(cleaned[2]["status"], "OK")  # same order ID, distinct line item
            self.assertEqual(cleaned[3]["status"], "NEDOSTAJE_ILI_NEISPRAVAN_IZNOS")
            self.assertEqual(cleaned[4]["status"], "NEISPRAVAN_DATUM")

            with (output / "sazetak_po_mjesecu.csv").open(encoding="utf-8-sig", newline="") as handle:
                summary = list(csv.DictReader(handle))
            self.assertEqual(summary, [
                {"mjesec": "2026-11", "broj_ukljucenih_redova": "2", "ukupno_eur": "145.00"},
                {"mjesec": "2026-12", "broj_ukljucenih_redova": "1", "ukupno_eur": "80.50"},
            ])

    def test_source_file_is_not_modified(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            run_demo(output)
            source_before = (output / "ulaz_sinteticki.csv").read_bytes()
            process_csv(
                output / "ulaz_sinteticki.csv",
                output / "izlaz_ocisceno.csv",
                output / "sazetak_po_mjesecu.csv",
            )
            self.assertEqual((output / "ulaz_sinteticki.csv").read_bytes(), source_before)

    def test_rejects_unexpected_schema(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            source = output / "bad.csv"
            source.write_text("datum,iznos_eur\n2026-11-01,2.00\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "CSV stupci"):
                process_csv(source, output / "clean.csv", output / "summary.csv")

    def test_fractional_cent_amount_is_flagged_not_rounded(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            source = output / "fractional_cent.csv"
            with source.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=INPUT_FIELDS)
                writer.writeheader()
                writer.writerow({
                    "datum": "2026-11-01",
                    "oznaka_naloga": "N-200",
                    "kategorija": "test",
                    "opis": "Iznos s dijelom centa",
                    "iznos_eur": "1.005",
                })
            result = process_csv(source, output / "clean.csv", output / "summary.csv")
            self.assertEqual(result["oznaceno_za_provjeru"], 1)
            with (output / "clean.csv").open(encoding="utf-8-sig", newline="") as handle:
                cleaned = list(csv.DictReader(handle))
            self.assertIn("NEDOSTAJE_ILI_NEISPRAVAN_IZNOS", cleaned[0]["status"])
            self.assertEqual(cleaned[0]["iznos_eur"], "1.005")

    @unittest.skipIf(load_workbook is None, "openpyxl nije instaliran")
    def test_xlsx_export_keeps_source_text_as_text_and_amounts_typed(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            source = output / "formula_text.csv"
            with source.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=INPUT_FIELDS)
                writer.writeheader()
                writer.writerow({
                    "datum": "2026-11-01",
                    "oznaka_naloga": "N-300",
                    "kategorija": "test",
                    "opis": '=HYPERLINK("https://example.invalid","click")',
                    "iznos_eur": "1.00",
                })
                writer.writerow({
                    "datum": "2026-11-02",
                    "oznaka_naloga": "N-301",
                    "kategorija": "test",
                    "opis": "Dio centa",
                    "iznos_eur": "1.005",
                })

            process_csv(source, output / "clean.csv", output / "summary.csv")
            workbook_path = output / "report.xlsx"
            export_xlsx(output / "clean.csv", output / "summary.csv", workbook_path)
            workbook = load_workbook(workbook_path, data_only=False)
            cleaned = workbook["Ocisceno"]
            self.assertEqual(cleaned["E2"].value, '=HYPERLINK("https://example.invalid","click")')
            self.assertEqual(cleaned["E2"].data_type, "s")
            self.assertEqual(cleaned["F2"].data_type, "n")
            self.assertEqual(cleaned["F3"].value, "1.005")
            self.assertEqual(cleaned["F3"].data_type, "s")
            self.assertEqual(workbook["Sazetak"]["C2"].value, 1.0)
            self.assertEqual(workbook["Sazetak"]["C2"].data_type, "n")

    @unittest.skipIf(load_workbook is None, "openpyxl nije instaliran")
    def test_xlsx_export_keeps_formula_like_text_payloads_as_strings(self):
        payloads = [
            "=1+1",
            "+1+1",
            "-1+1",
            "@SUM(1,1)",
            "＝1+1",
            "＋1+1",
            "－1+1",
            "＠SUM(1,1)",
            "\t=1+1",
            "\r=1+1",
            "\n=1+1",
            " =1+1",
            '=HYPERLINK("https://example.invalid","x"),=1+1',
            'safe prefix\n=1+1',
        ]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            source = output / "formula_payloads.csv"
            with source.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=INPUT_FIELDS)
                writer.writeheader()
                for index, payload in enumerate(payloads):
                    writer.writerow({
                        "datum": "2026-11-01",
                        "oznaka_naloga": f"N-{400 + index}",
                        "kategorija": "test",
                        "opis": payload,
                        "iznos_eur": "2.00",
                    })

            process_csv(source, output / "clean.csv", output / "summary.csv")
            # Canonical CSV must remain structurally parseable and preserve each
            # normalized source description; it is not declared spreadsheet-safe.
            with (output / "clean.csv").open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), len(payloads))
            self.assertTrue(all(row["status"] == "OK" for row in rows))
            self.assertEqual(
                [row["opis"] for row in rows],
                [payload.strip() for payload in payloads],
            )

            workbook_path = output / "formula_payloads.xlsx"
            export_xlsx(output / "clean.csv", output / "summary.csv", workbook_path)
            workbook = load_workbook(workbook_path, data_only=False)
            sheet = workbook["Ocisceno"]
            description_column = 5
            for row_index, payload in enumerate(payloads, start=2):
                cell = sheet.cell(row=row_index, column=description_column)
                self.assertEqual(cell.value, payload.strip())
                self.assertEqual(cell.data_type, "s")
            for worksheet in workbook.worksheets:
                self.assertFalse(
                    any(cell.data_type == "f" for row in worksheet.iter_rows() for cell in row),
                    "Nepouzdani tekst ne smije postati XLSX formula.",
                )

    @unittest.skipIf(load_workbook is None, "openpyxl nije instaliran")
    def test_xlsx_export_keeps_formula_like_payloads_as_text_in_every_text_column(self):
        payloads = [
            "=1+1",
            "+1+1",
            "-1+1",
            "@SUM(1,1)",
            "＝1+1",
            "＋1+1",
            "－1+1",
            "＠SUM(1,1)",
            "\t=1+1",
            "\r=1+1",
            "\n=1+1",
            " =1+1",
            '=HYPERLINK("https://example.invalid","x"),=1+1',
            "safe prefix\n=1+1",
        ]
        text_fields = ("datum", "oznaka_naloga", "kategorija", "opis", "iznos_eur")
        expected_cells = []

        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            source = output / "all_text_columns.csv"
            with source.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=INPUT_FIELDS)
                writer.writeheader()
                row_number = 0
                for field in text_fields:
                    for payload in payloads:
                        row = {
                            "datum": "2026-11-01",
                            "oznaka_naloga": f"N-{900 + row_number}",
                            "kategorija": "test",
                            "opis": "synthetic row",
                            "iznos_eur": "2.00",
                        }
                        row[field] = payload
                        writer.writerow(row)
                        expected_cells.append((row_number + 2, field, payload.strip()))
                        row_number += 1

                # A valid negative amount must remain numeric, not be neutralized.
                writer.writerow({
                    "datum": "2026-11-01",
                    "oznaka_naloga": "N-9999",
                    "kategorija": "test",
                    "opis": "Validan negativan iznos",
                    "iznos_eur": "-2.00",
                })

            process_csv(source, output / "clean.csv", output / "summary.csv")
            with (output / "clean.csv").open(encoding="utf-8-sig", newline="") as handle:
                cleaned_rows = list(csv.DictReader(handle))
            self.assertEqual(len(cleaned_rows), len(expected_cells) + 1)
            for cleaned_row, (_, field, expected) in zip(cleaned_rows, expected_cells):
                self.assertEqual(cleaned_row[field], expected)

            workbook_path = output / "all_text_columns.xlsx"
            export_xlsx(output / "clean.csv", output / "summary.csv", workbook_path)
            workbook = load_workbook(workbook_path, data_only=False)
            sheet = workbook["Ocisceno"]
            headers = {cell.value: cell.column for cell in sheet[1]}

            for row_index, field, expected in expected_cells:
                cell = sheet.cell(row=row_index, column=headers[field])
                self.assertEqual(cell.value, expected)
                self.assertEqual(cell.data_type, "s")

            negative_amount = sheet.cell(
                row=len(expected_cells) + 2,
                column=headers["iznos_eur"],
            )
            self.assertEqual(negative_amount.value, -2.0)
            self.assertEqual(negative_amount.data_type, "n")

            for worksheet in workbook.worksheets:
                self.assertFalse(
                    any(cell.data_type == "f" for row in worksheet.iter_rows() for cell in row),
                    "Nepouzdani tekst ne smije postati XLSX formula.",
                )

    def test_empty_input_produces_header_only_outputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            source = output / "empty.csv"
            with source.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=INPUT_FIELDS)
                writer.writeheader()
            result = process_csv(source, output / "clean.csv", output / "summary.csv")
            self.assertEqual(result, {
                "ukupno_redova": 0,
                "oznaceno_za_provjeru": 0,
                "ukljuceno_u_sazetak": 0,
            })
            with (output / "summary.csv").open(encoding="utf-8-sig", newline="") as handle:
                self.assertEqual(list(csv.DictReader(handle)), [])


if __name__ == "__main__":
    unittest.main()
