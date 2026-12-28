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


    def test_csv_round_trip_preserves_formula_like_text_without_claiming_spreadsheet_safety(self):
        # Canonical CSV must preserve source text exactly. This test deliberately
        # does NOT claim that spreadsheet applications will treat these cells as text.
        formula_like = ["=1+1", "+1+1", "-1+1", "@SUM(1,1)", "＝1+1", "＋1+1", "－1+1", "＠SUM(1,1)"]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            source = output / "formula_like.csv"
            with source.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=INPUT_FIELDS)
                writer.writeheader()
                for index, value in enumerate(formula_like):
                    writer.writerow({
                        "datum": "2026-11-01",
                        "oznaka_naloga": f"N-{400 + index}",
                        "kategorija": "test",
                        "opis": value,
                        "iznos_eur": "1.00",
                    })

            process_csv(source, output / "clean.csv", output / "summary.csv")
            with (output / "clean.csv").open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)
                self.assertEqual(tuple(reader.fieldnames or ()), (
                    "izvorni_red", "datum", "oznaka_naloga", "kategorija",
                    "opis", "iznos_eur", "status",
                ))
            self.assertEqual([row["opis"] for row in rows], formula_like)
            self.assertTrue(all(row["status"] == "OK" for row in rows))

    def test_csv_quoting_keeps_embedded_separators_and_newlines_in_one_field(self):
        payload = 'tekst, "navodnik"; novi red\\ndrugi red =1+1'
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            source = output / "quoted_text.csv"
            with source.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=INPUT_FIELDS)
                writer.writeheader()
                writer.writerow({
                    "datum": "2026-11-01",
                    "oznaka_naloga": "N-499",
                    "kategorija": "test",
                    "opis": payload,
                    "iznos_eur": "1.00",
                })

            process_csv(source, output / "clean.csv", output / "summary.csv")
            with (output / "clean.csv").open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)
            self.assertEqual(len(rows), 1)
            self.assertEqual(len(rows[0]), 7)
            self.assertEqual(rows[0]["opis"], payload)


if __name__ == "__main__":
    unittest.main()
