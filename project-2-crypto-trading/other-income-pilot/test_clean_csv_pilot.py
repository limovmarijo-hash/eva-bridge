import csv
import os
import tempfile
import unittest
from pathlib import Path

from clean_csv_pilot import clean_csv, neutralize_for_spreadsheet, parse_amount, parse_date


SAMPLE = """datum;oznaka_naloga;kategorija;opis;iznos_eur
2026-12-01;N-001;Usluga;Servis;120,00
02.12.2026;N-002;Materijal;Dijelovi;45,50
2026-12-03;N-002;Usluga;Mogući duplikat;80,00
31.02.2026;N-004;Ostalo;Neispravan datum;20,00
2026-12-05;N-005;Usluga;Prazan iznos;
2026-12-06;N-006;Materijal;Decimalna točka;12.75
2026-12-07;N-007;Usluga;Europski zapis tisućice;1.234,56
;N-008;Ostalo;Prazan datum;15,00
2026-12-09;N-009;Usluga;Povrat;-5,00
"""


class CleanCsvPilotTests(unittest.TestCase):
    def test_date_formats(self):
        self.assertEqual(parse_date("2026-12-01").isoformat(), "2026-12-01")
        self.assertEqual(parse_date("02.12.2026").isoformat(), "2026-12-02")
        with self.assertRaises(ValueError):
            parse_date("31.02.2026")

    def test_amount_formats(self):
        self.assertEqual(parse_amount("120,00"), parse_amount("120.00"))
        self.assertEqual(parse_amount("1.234,56"), parse_amount("1234.56"))
        self.assertEqual(parse_amount("-5,00"), parse_amount("-5.00"))
        with self.assertRaises(ValueError):
            parse_amount("1,234.56")
        with self.assertRaises(ValueError):
            parse_amount("")

    def test_formula_neutralization_prefixes(self):
        cases = ("=HYPERLINK(1)", "+SUM(1,1)", "-cmd", "@SUM(A1:A2)", "  =1+1", "\t=1+1", "\r@cmd", "\u00a0=1+1", "\ufeff=1+1")
        for value in cases:
            safe, changed = neutralize_for_spreadsheet(value)
            self.assertTrue(changed, value)
            self.assertTrue(safe.startswith("'"), value)
        safe, changed = neutralize_for_spreadsheet("ordinary text")
        self.assertFalse(changed)
        self.assertEqual(safe, "ordinary text")

    def test_full_width_formula_prefixes_are_neutralized(self):
        cases = ("＝1+1", "＋SUM(1,1)", "－cmd", "＠SUM(A1:A2)",
                 "  ＝1+1", "\u00a0＋1+1", "\ufeff＠cmd")
        for value in cases:
            with self.subTest(value=value):
                safe, changed = neutralize_for_spreadsheet(value)
                self.assertTrue(changed, value)
                self.assertEqual(safe, "'" + value)

    def test_full_width_payloads_are_neutralized_in_every_untrusted_text_field(self):
        formula_sample = (
            "datum;oznaka_naloga;kategorija;opis;iznos_eur\n"
            "＝2026-12-01;＠REF;＋SUM(1,1);－cmd;＝1+1\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "full_width_input.csv"
            source.write_text(formula_sample, encoding="utf-8")
            output = root / "out"
            summary = clean_csv(source, output)

            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle, delimiter=";"))

            for field, prefix in (
                ("datum", "＝"), ("oznaka_naloga", "＠"),
                ("kategorija", "＋"), ("opis", "－"), ("iznos_eur", "＝"),
            ):
                self.assertTrue(row[field].startswith("'" + prefix), field)
            self.assertEqual(
                set(row["neutralized_fields"].split(";")),
                {"datum", "oznaka_naloga", "kategorija", "opis", "iznos_eur"},
            )
            self.assertEqual(summary["formula_neutralized_cells"], 5)

    def test_valid_negative_numeric_amount_is_not_neutralized(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "negative_amount.csv"
            source.write_text(
                "datum;oznaka_naloga;kategorija;opis;iznos_eur\n"
                "2026-12-01;N-NEG;Povrat;Povrat;-5,00\n",
                encoding="utf-8",
            )
            output = root / "out"
            clean_csv(source, output)
            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(row["iznos_eur"], "-5,00")
            self.assertNotIn("iznos_eur", row["neutralized_fields"].split(";"))

    def test_fractional_cent_amount_is_flagged_and_never_rounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "fractional_cent.csv"
            source.write_text(
                "datum;oznaka_naloga;kategorija;opis;iznos_eur\n"
                "2026-12-01;N-EXACT;Usluga;Tocan iznos;12,34\n"
                "2026-12-02;N-FRACTION;Usluga;Dio centa;1.005\n",
                encoding="utf-8",
            )
            original_bytes = source.read_bytes()
            output = root / "out"
            summary = clean_csv(source, output)

            self.assertEqual(source.read_bytes(), original_bytes)
            self.assertEqual(summary["valid_amount_rows"], 1)
            self.assertEqual(summary["rows_in_monthly_totals"], 1)
            self.assertEqual(summary["sum_of_all_valid_amounts_eur"], "12.34")
            self.assertEqual(
                summary["monthly_totals"]["2026-12"],
                {"amount_eur": "12.34", "row_count": 1},
            )

            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(rows[0]["iznos_eur"], "12,34")
            self.assertEqual(rows[0]["iznos_eur_normalized"], "12.34")
            self.assertEqual(rows[1]["iznos_eur"], "1.005")
            self.assertEqual(rows[1]["iznos_eur_normalized"], "")
            self.assertIn("fractional_cent_amount", rows[1]["quality_flags"])

            with (output / "issues.csv").open(encoding="utf-8", newline="") as handle:
                issues = list(csv.DictReader(handle, delimiter=";"))
            fractional_issue = next(
                item for item in issues if item["code"] == "fractional_cent_amount"
            )
            self.assertEqual(fractional_issue["original_value"], "1.005")
            self.assertEqual(len(fractional_issue["original_value_sha256"]), 64)

    def test_sample_preserves_rows_and_flags_without_deleting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "synthetic_input.csv"
            source.write_text(SAMPLE, encoding="utf-8")
            output = root / "out"
            summary = clean_csv(source, output)

            self.assertEqual(summary["total_rows"], 9)
            self.assertEqual(summary["valid_date_rows"], 7)
            self.assertEqual(summary["valid_amount_rows"], 8)
            self.assertEqual(summary["rows_in_monthly_totals"], 6)
            self.assertEqual(summary["sum_of_all_valid_amounts_eur"], "1522.81")
            self.assertEqual(summary["monthly_totals"]["2026-12"]["amount_eur"], "1487.81")
            self.assertEqual(summary["monthly_totals"]["2026-12"]["row_count"], 6)
            self.assertEqual(summary["duplicate_order_ids"], ["N-002"])
            self.assertEqual(summary["issue_counts"]["duplicate_order_id"], 1)
            self.assertEqual(summary["issue_counts"]["invalid_date"], 1)
            self.assertEqual(summary["issue_counts"]["blank_date"], 1)
            self.assertEqual(summary["issue_counts"]["blank_amount"], 1)

            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                cleaned = list(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(len(cleaned), 9)
            self.assertEqual(cleaned[2]["datum"], "2026-12-03")
            self.assertIn("duplicate_order_id", cleaned[2]["quality_flags"])
            self.assertEqual(cleaned[3]["datum"], "31.02.2026")
            self.assertEqual(cleaned[3]["datum_iso"], "")
            self.assertEqual(cleaned[4]["iznos_eur"], "")
            self.assertEqual(cleaned[4]["iznos_eur_normalized"], "")
            self.assertEqual(cleaned[8]["iznos_eur"], "-5,00")  # valid negative amount stays numeric

            with (output / "issues.csv").open(encoding="utf-8", newline="") as handle:
                issues = list(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(len(issues), 4)

    def test_formula_payloads_are_neutralized_in_cleaned_and_issues_csv(self):
        formula_sample = (
            "datum;oznaka_naloga;kategorija;opis;iznos_eur\n"
            "2026-12-01;@REF;=HYPERLINK(1);  =1+1;=HYPERLINK(1)\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "formula_input.csv"
            source.write_text(formula_sample, encoding="utf-8")
            output = root / "out"
            summary = clean_csv(source, output)

            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle, delimiter=";"))
            self.assertTrue(row["oznaka_naloga"].startswith("'@"))
            self.assertTrue(row["kategorija"].startswith("'="))
            self.assertTrue(row["opis"].startswith("'  ="))
            self.assertTrue(row["iznos_eur"].startswith("'="))
            self.assertIn("oznaka_naloga", row["neutralized_fields"])
            self.assertEqual(summary["formula_neutralized_cells"], 4)

            with (output / "issues.csv").open(encoding="utf-8", newline="") as handle:
                issues = list(csv.DictReader(handle, delimiter=";"))
            amount_issue = next(item for item in issues if item["field"] == "iznos_eur")
            self.assertTrue(amount_issue["original_value"].startswith("'="))
            self.assertEqual(amount_issue["neutralized_for_spreadsheet"], "true")
            self.assertEqual(len(amount_issue["original_value_sha256"]), 64)


    def test_formula_like_headers_are_neutralized_in_cleaned_csv(self):
        risky_headers = ("=FORMULA", "+FORMULA", "-FORMULA", "@FORMULA",
                         "＝FORMULA", "＋FORMULA", "－FORMULA", "＠FORMULA")
        headers = list(("datum", "oznaka_naloga", "kategorija", "opis", "iznos_eur")) + list(risky_headers)
        values = ["2026-12-01", "N-HEADER", "Usluga", "Opis", "10,00"] + ["ordinary"] * len(risky_headers)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "header_input.csv"
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle, delimiter=";")
                writer.writerow(headers)
                writer.writerow(values)
            output = root / "out"
            summary = clean_csv(source, output)

            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle, delimiter=";")
                row = next(reader)
                output_headers = reader.fieldnames

            expected = ["'" + header for header in risky_headers]
            self.assertEqual(output_headers[5:],
                             expected + ["datum_iso", "iznos_eur_normalized",
                                         "quality_flags", "neutralized_fields", "extra_fields_raw"])
            self.assertTrue(all(row[header] == "ordinary" for header in expected))
            self.assertEqual(
                summary["neutralized_headers"],
                [{"original": raw, "output": safe}
                 for raw, safe in zip(risky_headers, expected)],
            )

    def test_header_neutralization_collision_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "collision.csv"
            source.write_text(
                "datum;oznaka_naloga;kategorija;opis;iznos_eur;=payload;'=payload\n"
                "2026-12-01;N-1;Usluga;Opis;1,00;one;two\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "header_neutralization_collision"):
                clean_csv(source, root / "out")



    def test_formula_like_headers_with_leading_whitespace_and_controls_are_neutralized(self):
        risky_headers = ("  =PAYLOAD", "\t=PAYLOAD", "\r@PAYLOAD", "\n+PAYLOAD",
                         "\ufeff＝PAYLOAD", "\u00a0＠PAYLOAD")
        headers = ["datum", "oznaka_naloga", "kategorija", "opis", "iznos_eur", *risky_headers]
        values = ["2026-12-01", "N-HEADER-EDGE", "Usluga", "Opis", "10,00",
                  *("ordinary" for _ in risky_headers)]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "header_edge_input.csv"
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle, delimiter=";")
                writer.writerow(headers)
                writer.writerow(values)
            output = root / "out"
            summary = clean_csv(source, output)

            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle, delimiter=";")
                row = next(reader)
                output_headers = reader.fieldnames

            expected = ["'" + header for header in risky_headers]
            self.assertEqual(output_headers[5:5 + len(expected)], expected)
            self.assertTrue(all(row[header] == "ordinary" for header in expected))
            self.assertEqual(
                summary["neutralized_headers"],
                [{"original": raw, "output": safe}
                 for raw, safe in zip(risky_headers, expected)],
            )

    def test_source_preservation_guard_rejects_symlink_output_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.csv"
            source.write_text(SAMPLE, encoding="utf-8")
            original = source.read_bytes()
            output = root / "out"
            output.mkdir()
            try:
                (output / "cleaned.csv").symlink_to(source)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"Symlink creation unavailable: {exc}")

            with self.assertRaisesRegex(ValueError, "input_output_path_collision"):
                clean_csv(source, output)
            self.assertEqual(source.read_bytes(), original)

    def test_source_preservation_guard_rejects_hardlink_output_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.csv"
            source.write_text(SAMPLE, encoding="utf-8")
            original = source.read_bytes()
            output = root / "out"
            output.mkdir()
            try:
                os.link(source, output / "issues.csv")
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"Hard-link creation unavailable: {exc}")

            with self.assertRaisesRegex(ValueError, "input_output_path_collision"):
                clean_csv(source, output)
            self.assertEqual(source.read_bytes(), original)

    def test_input_cannot_be_overwritten_by_any_output_path(self):
        for output_name in ("cleaned.csv", "issues.csv", "summary.json"):
            with self.subTest(output_name=output_name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    source = root / output_name
                    source.write_text(SAMPLE, encoding="utf-8")
                    original_bytes = source.read_bytes()

                    with self.assertRaisesRegex(ValueError, "input_output_path_collision"):
                        clean_csv(source, root)

                    self.assertEqual(source.read_bytes(), original_bytes)


if __name__ == "__main__":
    unittest.main()
