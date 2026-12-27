import csv
import tempfile
import unittest
from pathlib import Path

from clean_csv_pilot import clean_csv, parse_amount, parse_date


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

            with (output / "issues.csv").open(encoding="utf-8", newline="") as handle:
                issues = list(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(len(issues), 4)


if __name__ == "__main__":
    unittest.main()
