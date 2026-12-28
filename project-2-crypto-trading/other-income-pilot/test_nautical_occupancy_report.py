import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

from nautical_occupancy_report import build_report


AVAILABILITY = """vessel_code;season_start;season_end_exclusive
V001;2026-07-01;2026-08-01
V002;2026-07-15;2026-08-02
"""

BOOKINGS = """vessel_code;start_date;end_date_exclusive;status
V001;2026-07-01;2026-07-02;confirmed
V001;2026-07-02;2026-07-04;confirmed
V001;2026-07-03;2026-07-05;confirmed
V001;2026-07-10;2026-07-12;cancelled
V001;2026-07-12;2026-07-13;inquiry
V002;2026-07-31;2026-08-02;confirmed
V001;2026-08-01;2026-08-02;confirmed
V999;2026-07-01;2026-07-02;confirmed
V001;2026-07-15;2026-07-15;confirmed
V001;2026/07/20;2026-07-21;confirmed
V001;2026-07-20;2026-07-21;pending
"""


class NauticalOccupancyReportTests(unittest.TestCase):
    def make_inputs(self, root: Path, availability: str = AVAILABILITY, bookings: str = BOOKINGS):
        availability_path = root / "availability.csv"
        bookings_path = root / "bookings.csv"
        availability_path.write_text(availability, encoding="utf-8")
        bookings_path.write_text(bookings, encoding="utf-8")
        return availability_path, bookings_path

    def test_exclusive_end_and_month_split_and_unique_overlap_days(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability, bookings = self.make_inputs(root)
            output = root / "out"
            summary = build_report(availability, bookings, output)

            with (output / "monthly_report.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle, delimiter=";"))
            by_key = {(row["vessel_code"], row["month"]): row for row in rows}

            a_july = by_key[("V001", "2026-07")]
            self.assertEqual(a_july["available_days"], "31")
            self.assertEqual(a_july["booked_days"], "4")
            self.assertEqual(a_july["utilization_pct"], "12.90")
            self.assertEqual(a_july["confirmed_booking_starts"], "3")
            self.assertEqual(a_july["cancelled_booking_starts"], "1")
            self.assertEqual(a_july["inquiry_starts"], "1")
            self.assertEqual(a_july["overlap_conflict_days"], "1")

            b_july = by_key[("V002", "2026-07")]
            b_august = by_key[("V002", "2026-08")]
            self.assertEqual(b_july["available_days"], "17")
            self.assertEqual(b_july["booked_days"], "1")
            self.assertEqual(b_july["utilization_pct"], "5.88")
            self.assertEqual(b_august["available_days"], "1")
            self.assertEqual(b_august["booked_days"], "1")
            self.assertEqual(b_august["utilization_pct"], "100.00")

            self.assertEqual(summary["accepted_booking_rows"], 6)
            self.assertEqual(summary["confirmed_booking_count"], 4)
            self.assertEqual(summary["cancelled_booking_count"], 1)
            self.assertEqual(summary["inquiry_count"], 1)
            self.assertEqual(summary["issue_counts"]["overlapping_confirmed_bookings"], 2)

    def test_invalid_unknown_and_out_of_season_rows_are_flagged_and_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability, bookings = self.make_inputs(root)
            summary = build_report(availability, bookings, root / "out")
            self.assertEqual(summary["issue_counts"]["booking_outside_season"], 1)
            self.assertEqual(summary["issue_counts"]["unknown_vessel"], 1)
            self.assertEqual(summary["issue_counts"]["invalid_booking_interval"], 1)
            self.assertEqual(summary["issue_counts"]["invalid_booking_date"], 1)
            self.assertEqual(summary["issue_counts"]["unknown_booking_status"], 1)

    def test_extra_personal_data_column_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability = root / "availability.csv"
            bookings = root / "bookings.csv"
            availability.write_text(AVAILABILITY, encoding="utf-8")
            bookings.write_text(
                "vessel_code;start_date;end_date_exclusive;status;guest_email\n"
                "V001;2026-07-01;2026-07-02;confirmed;guest@example.test\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "unexpected_columns"):
                build_report(availability, bookings, root / "out")

    def test_duplicate_vessel_availability_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability = root / "availability.csv"
            bookings = root / "bookings.csv"
            availability.write_text(
                "vessel_code;season_start;season_end_exclusive\n"
                "V001;2026-07-01;2026-08-01\n"
                "V001;2026-07-01;2026-08-01\n",
                encoding="utf-8",
            )
            bookings.write_text(BOOKINGS, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate_vessel_availability"):
                build_report(availability, bookings, root / "out")

    def test_duplicate_booking_row_is_flagged_and_not_double_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bookings_text = (
                "vessel_code;start_date;end_date_exclusive;status\n"
                "V001;2026-07-01;2026-07-02;confirmed\n"
                "V001;2026-07-01;2026-07-02;confirmed\n"
            )
            availability, bookings = self.make_inputs(
                root,
                "vessel_code;season_start;season_end_exclusive\nV001;2026-07-01;2026-08-01\n",
                bookings_text,
            )
            output = root / "out"
            summary = build_report(availability, bookings, output)
            self.assertEqual(summary["accepted_booking_rows"], 1)
            self.assertEqual(summary["issue_counts"]["duplicate_booking_row"], 1)
            with (output / "monthly_report.csv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(row["booked_days"], "1")

    def test_formula_like_vessel_code_is_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability, bookings = self.make_inputs(
                root,
                "vessel_code;season_start;season_end_exclusive\n"
                "V001;2026-07-01;2026-07-03\n"
                "=HYPERLINK(1);2026-07-01;2026-07-03\n",
                "vessel_code;start_date;end_date_exclusive;status\n"
                "V001;2026-07-01;2026-07-02;confirmed\n"
                "=HYPERLINK(1);2026-07-01;2026-07-02;confirmed\n",
            )
            output = root / "out"
            summary = build_report(availability, bookings, output)
            self.assertEqual(summary["issue_counts"]["invalid_vessel_code"], 2)
            with (output / "monthly_report.csv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(row["vessel_code"], "V001")

    def test_vessel_name_and_registration_like_codes_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability, bookings = self.make_inputs(
                root,
                "vessel_code;season_start;season_end_exclusive\n"
                "V001;2026-07-01;2026-07-03\n"
                "M/B Aurora;2026-07-01;2026-07-03\n",
                "vessel_code;start_date;end_date_exclusive;status\n"
                "V001;2026-07-01;2026-07-02;confirmed\n"
                "ABC-123;2026-07-01;2026-07-02;confirmed\n",
            )
            summary = build_report(availability, bookings, root / "out")
            self.assertEqual(summary["issue_counts"]["invalid_vessel_code"], 2)
            self.assertEqual(summary["vessel_count"], 1)
            self.assertEqual(summary["accepted_booking_rows"], 1)

    def test_inputs_are_unchanged_and_nonempty_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability, bookings = self.make_inputs(root)
            before = (
                hashlib.sha256(availability.read_bytes()).hexdigest(),
                hashlib.sha256(bookings.read_bytes()).hexdigest(),
            )
            output = root / "out"
            build_report(availability, bookings, output)
            after = (
                hashlib.sha256(availability.read_bytes()).hexdigest(),
                hashlib.sha256(bookings.read_bytes()).hexdigest(),
            )
            self.assertEqual(before, after)
            with self.assertRaises(FileExistsError):
                build_report(availability, bookings, output)


    def test_vessel_code_requires_ascii_v_and_three_to_five_digits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability_text = (
                "vessel_code;season_start;season_end_exclusive\\n"
                "V123;2026-07-01;2026-08-01\\n"
                "V12345;2026-07-01;2026-08-01\\n"
                "V12;2026-07-01;2026-08-01\\n"
                "V123456;2026-07-01;2026-08-01\\n"
                "v123;2026-07-01;2026-08-01\\n"
                "V１２３;2026-07-01;2026-08-01\\n"
            )
            bookings_text = (
                "vessel_code;start_date;end_date_exclusive;status\\n"
                "V123;2026-07-01;2026-07-02;confirmed\\n"
                "V12345;2026-07-01;2026-07-02;confirmed\\n"
                "V12;2026-07-01;2026-07-02;confirmed\\n"
                "V123456;2026-07-01;2026-07-02;confirmed\\n"
                "v123;2026-07-01;2026-07-02;confirmed\\n"
                "V１２３;2026-07-01;2026-07-02;confirmed\\n"
            )
            availability, bookings = self.make_inputs(root, availability_text, bookings_text)
            summary = build_report(availability, bookings, root / "out")
            self.assertEqual(summary["vessel_count"], 2)
            self.assertEqual(summary["accepted_booking_rows"], 2)
            self.assertEqual(summary["issue_counts"]["invalid_vessel_code"], 8)


if __name__ == "__main__":
    unittest.main()
