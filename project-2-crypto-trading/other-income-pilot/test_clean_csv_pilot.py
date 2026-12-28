import csv
from decimal import Decimal
import os
import subprocess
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

    def test_amount_precision_boundary_and_oversized_row_handling(self):
        # 26 integer digits plus two decimal places fit the default Decimal
        # precision; 27 integer digits do not and must become a row-level issue.
        self.assertEqual(parse_amount("9" * 26), Decimal("9" * 26).quantize(Decimal("0.01")))
        oversized = "9" * 27
        with self.assertRaisesRegex(ValueError, "amount_out_of_range"):
            parse_amount(oversized)

        sample = (
            "datum;oznaka_naloga;kategorija;opis;iznos_eur\n"
            f"2026-12-01;N-103;Usluga;Iznos izvan podržanog raspona;{oversized}\n"
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "oversized_amount.csv"
            source.write_text(sample, encoding="utf-8")
            original = source.read_bytes()
            output = root / "out"

            summary = clean_csv(source, output)

            self.assertEqual(summary["total_rows"], 1)
            self.assertEqual(summary["valid_amount_rows"], 0)
            self.assertEqual(summary["rows_in_monthly_totals"], 0)
            self.assertEqual(summary["issue_counts"]["amount_out_of_range"], 1)
            self.assertEqual(source.read_bytes(), original)
            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(row["iznos_eur"], oversized)
            self.assertEqual(row["iznos_eur_normalized"], "")

    def test_large_valid_amount_aggregates_remain_exact_to_cents(self):
        amount = "9" * 26 + ".99"
        sample = (
            "datum;oznaka_naloga;kategorija;opis;iznos_eur\\n"
            f"2026-12-01;N-201;Usluga;Veliki iznos A;{amount}\\n"
            f"2026-12-02;N-202;Usluga;Veliki iznos B;{amount}\\n"
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "large_valid_amounts.csv"
            source.write_text(sample, encoding="utf-8")
            summary = clean_csv(source, root / "out")

            expected = "199999999999999999999999999.98"
            self.assertEqual(summary["valid_amount_rows"], 2)
            self.assertEqual(summary["sum_of_all_valid_amounts_eur"], expected)
            self.assertEqual(
                summary["monthly_totals"]["2026-12"]["amount_eur"], expected
            )
            self.assertEqual(
                summary["category_totals"]["Usluga"]["amount_eur"], expected
            )

    def test_formula_neutralization_prefixes(self):
        cases = ("=HYPERLINK(1)", "+SUM(1,1)", "-cmd", "@SUM(A1:A2)", "  =1+1", "\t=1+1", "\r@cmd", "\u00a0=1+1", "\ufeff=1+1", "\u2003=1+1", "\u2007=1+1", "\u202f=1+1", "\u205f=1+1", "\u3000=1+1", "\v=1+1", "\f=1+1")
        for value in cases:
            safe, changed = neutralize_for_spreadsheet(value)
            self.assertTrue(changed, value)
            self.assertTrue(safe.startswith("'"), value)
        safe, changed = neutralize_for_spreadsheet("ordinary text")
        self.assertFalse(changed)
        self.assertEqual(safe, "ordinary text")

        control_prefix_cases = (" \tordinary text", "\u2003\rordinary text", "\ufeff\tordinary text")
        for value in control_prefix_cases:
            with self.subTest(value=value):
                safe, changed = neutralize_for_spreadsheet(value)
                self.assertTrue(changed)
                self.assertTrue(safe.startswith("'"))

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


    def test_unicode_formula_prefixes_are_neutralized_in_exported_csv_files(self):
        formula_sample = (
            "datum;oznaka_naloga;kategorija;opis;iznos_eur\n"
            "\u2003=2026-12-01;\u202f=@REF;\u3000=HYPERLINK(1);\u205f=1+1;\u2007=1+1\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "unicode_formula_input.csv"
            source.write_text(formula_sample, encoding="utf-8")
            output = root / "out"
            summary = clean_csv(source, output)

            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle, delimiter=";"))
            for field in ("datum", "oznaka_naloga", "kategorija", "opis", "iznos_eur"):
                with self.subTest(field=field):
                    self.assertTrue(row[field].startswith("'"), (field, row[field]))
            self.assertEqual(
                set(row["neutralized_fields"].split(";")),
                {"datum", "oznaka_naloga", "kategorija", "opis", "iznos_eur"},
            )
            self.assertEqual(summary["formula_neutralized_cells"], 5)

            with (output / "issues.csv").open(encoding="utf-8", newline="") as handle:
                issues = list(csv.DictReader(handle, delimiter=";"))
            self.assertEqual({item["field"] for item in issues}, {"datum", "iznos_eur"})
            for item in issues:
                self.assertTrue(item["original_value"].startswith("'"))
                self.assertEqual(item["neutralized_for_spreadsheet"], "true")


    def test_formula_like_unicode_header_is_neutralized_in_cleaned_csv(self):
        unsafe_header = "\u2003=HYPERLINK(1)"
        sample = (
            "datum;oznaka_naloga;kategorija;opis;iznos_eur;" + unsafe_header + "\n"
            "2026-12-01;N-100;Usluga;Opis;10,00;external value\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "header_formula_input.csv"
            source.write_text(sample, encoding="utf-8")
            original_bytes = source.read_bytes()
            output = root / "out"

            summary = clean_csv(source, output)

            safe_header = "'" + unsafe_header
            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle, delimiter=";")
                row = next(reader)
                self.assertIn(safe_header, reader.fieldnames)
                self.assertNotIn(unsafe_header, reader.fieldnames)
            self.assertEqual(row[safe_header], "external value")
            self.assertEqual(summary["formula_neutralized_headers"], 1)
            self.assertEqual(source.read_bytes(), original_bytes)


    def test_rejects_header_collision_after_spreadsheet_neutralization(self):
        unsafe_header = "\u2003=1+1"
        colliding_safe_header = "'" + unsafe_header
        sample = (
            "datum;oznaka_naloga;kategorija;opis;iznos_eur;"
            + unsafe_header + ";" + colliding_safe_header + "\n"
            "2026-12-01;N-101;Usluga;Opis;10,00;first;second\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "header_collision_input.csv"
            source.write_text(sample, encoding="utf-8")

            with self.assertRaisesRegex(
                ValueError, "spreadsheet_safe_header_collision"
            ):
                clean_csv(source, root / "out")


    def test_formula_like_header_name_is_neutralized_in_metadata_cell(self):
        unsafe_header = "\u2003=HYPERLINK(1)"
        sample = (
            "datum;oznaka_naloga;kategorija;opis;iznos_eur;" + unsafe_header + "\n"
            "2026-12-01;N-102;Usluga;Opis;10,00;=1+1\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "header_metadata_formula_input.csv"
            source.write_text(sample, encoding="utf-8")
            output = root / "out"

            clean_csv(source, output)

            safe_header = "'" + unsafe_header
            with (output / "cleaned.csv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle, delimiter=";"))
            self.assertTrue(row[safe_header].startswith("'="))
            self.assertEqual(row["neutralized_fields"], safe_header)
            self.assertTrue(row["neutralized_fields"].startswith("'"))


    def test_rejects_output_path_collision_without_overwriting_source(self):
        for output_name in ("cleaned.csv", "issues.csv", "summary.json"):
            with self.subTest(output_name=output_name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                source = root / output_name
                source.write_text(SAMPLE, encoding="utf-8")
                original_bytes = source.read_bytes()

                with self.assertRaisesRegex(
                    ValueError, "input_output_path_collision"
                ):
                    clean_csv(source, root)

                self.assertEqual(source.read_bytes(), original_bytes)


    def test_rejects_hard_link_alias_for_every_output_without_overwriting_source(self):
        for output_name in ("cleaned.csv", "issues.csv", "summary.json"):
            with self.subTest(output_name=output_name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                source = root / "synthetic_input.csv"
                source.write_text(SAMPLE, encoding="utf-8")
                original_bytes = source.read_bytes()
                output = root / "out"
                output.mkdir()
                alias = output / output_name
                try:
                    os.link(source, alias)
                except (OSError, NotImplementedError) as exc:
                    self.skipTest(f"hard links unavailable on this runner: {exc}")

                with self.assertRaisesRegex(
                    ValueError, "input_output_path_collision"
                ):
                    clean_csv(source, output)

                self.assertEqual(source.read_bytes(), original_bytes)
                self.assertEqual(alias.read_bytes(), original_bytes)
                self.assertTrue(os.path.samefile(source, alias))


    def test_rejects_symlinked_output_directory_and_ancestor(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "synthetic_input.csv"
            source.write_text(SAMPLE, encoding="utf-8")
            target = root / "target"
            target.mkdir()
            linked_output = root / "linked-output"
            try:
                linked_output.symlink_to(target, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks unavailable: {exc}")

            with self.assertRaisesRegex(
                ValueError, "output_directory_path_link_rejected"
            ):
                clean_csv(source, linked_output)
            self.assertEqual(list(target.iterdir()), [])

            linked_parent = root / "linked-parent"
            linked_parent.symlink_to(target, target_is_directory=True)
            with self.assertRaisesRegex(
                ValueError, "output_directory_path_link_rejected"
            ):
                clean_csv(source, linked_parent / "nested-output")
            self.assertEqual(list(target.iterdir()), [])

    def test_rejects_output_directory_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "synthetic_input.csv"
            source.write_text(SAMPLE, encoding="utf-8")
            target = root / "victim"
            target.mkdir()
            redirected = root / "child" / ".." / "victim"
            with self.assertRaisesRegex(
                ValueError, "output_directory_path_traversal_rejected"
            ):
                clean_csv(source, redirected)
            self.assertEqual(list(target.iterdir()), [])

    def test_rejects_windows_junction_output_directory(self):
        if os.name != "nt":
            self.skipTest("Windows junction behavior is tested on Windows only")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "synthetic_input.csv"
            source.write_text(SAMPLE, encoding="utf-8")
            target = root / "external-output"
            target.mkdir()
            junction = root / "junction-output"
            command = (
                "$ErrorActionPreference = 'Stop'; "
                + f"New-Item -ItemType Junction -Path '{junction}' "
                + f"-Target '{target}' | Out-Null"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not junction.exists():
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")

            with self.assertRaisesRegex(
                ValueError, "output_directory_path_link_rejected"
            ):
                clean_csv(source, junction)
            self.assertEqual(list(target.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
