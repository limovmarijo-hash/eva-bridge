from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from clean_csv_pilot import neutralize_for_spreadsheet

AVAILABILITY_FIELDS = ("vessel_code", "season_start", "season_end_exclusive")
BOOKING_FIELDS = ("vessel_code", "start_date", "end_date_exclusive", "status")
STATUSES = {"confirmed", "cancelled", "inquiry"}
# Require an operator-generated pseudonymous code, never a vessel name or registration.
VESSEL_CODE_PATTERN = re.compile(r"V[0-9]{3,5}\\Z")
REPORT_FIELDS = (
    "vessel_code", "month", "available_days", "booked_days", "utilization_pct",
    "confirmed_booking_starts", "cancelled_booking_starts", "inquiry_starts",
    "overlap_conflict_days",
)


def parse_iso_date(value: str) -> date:
    text = (value or "").strip()
    if not text:
        raise ValueError("blank_date")
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError("invalid_iso_date") from exc
    if parsed.isoformat() != text:
        raise ValueError("invalid_iso_date")
    return parsed


def read_strict_csv(path: Path, expected_fields: tuple[str, ...], delimiter: str) -> list[tuple[int, dict[str, str]]]:
    rows: list[tuple[int, dict[str, str]]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValueError(f"duplicate_column_names:{path.name}")
        if tuple(headers) != expected_fields:
            raise ValueError(f"unexpected_columns:{path.name}:expected={','.join(expected_fields)}")
        for row_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(f"extra_columns:{path.name}:row={row_number}")
            values = {field: (row.get(field) or "").strip() for field in expected_fields}
            if not any(values.values()):
                continue
            rows.append((row_number, values))
    return rows


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def month_key(day: date) -> str:
    return day.strftime("%Y-%m")


def month_days(start: date, end_exclusive: date) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    current = start
    while current < end_exclusive:
        counts[month_key(current)] += 1
        current += timedelta(days=1)
    return dict(counts)


def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields), delimiter=";", extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def build_report(availability_path: Path, bookings_path: Path, output_dir: Path, delimiter: str = ";") -> dict[str, Any]:
    availability_path = availability_path.resolve()
    bookings_path = bookings_path.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.iterdir()):
        raise FileExistsError("output_directory_not_empty")

    availability_rows = read_strict_csv(availability_path, AVAILABILITY_FIELDS, delimiter)
    booking_rows = read_strict_csv(bookings_path, BOOKING_FIELDS, delimiter)
    if not availability_rows:
        raise ValueError("availability_file_has_no_rows")

    availability: dict[str, tuple[date, date]] = {}
    issues: list[dict[str, Any]] = []
    issue_counts: Counter[str] = Counter()

    def add_issue(row_number: int, code: str, related: str = "") -> None:
        issues.append({
            "row_number": row_number,
            "related_row_numbers": related,
            "code": code,
        })
        issue_counts[code] += 1

    for row_number, row in availability_rows:
        vessel = row["vessel_code"]
        if not vessel:
            add_issue(row_number, "blank_vessel_code")
            continue
        if not VESSEL_CODE_PATTERN.fullmatch(vessel):
            add_issue(row_number, "invalid_vessel_code")
            continue
        if vessel in availability:
            raise ValueError(f"duplicate_vessel_availability:{vessel}")
        try:
            start = parse_iso_date(row["season_start"])
            end = parse_iso_date(row["season_end_exclusive"])
        except ValueError:
            add_issue(row_number, "invalid_season_date")
            continue
        if start >= end:
            add_issue(row_number, "invalid_season_interval")
            continue
        availability[vessel] = (start, end)

    if not availability:
        raise ValueError("no_valid_vessel_availability")

    accepted_bookings: list[dict[str, Any]] = []
    seen_bookings: dict[tuple[str, date, date, str], int] = {}
    counts_by_vessel_month: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)

    for row_number, row in booking_rows:
        vessel = row["vessel_code"]
        if not vessel:
            add_issue(row_number, "blank_vessel_code")
            continue
        if not VESSEL_CODE_PATTERN.fullmatch(vessel):
            add_issue(row_number, "invalid_vessel_code")
            continue
        if vessel not in availability:
            add_issue(row_number, "unknown_vessel")
            continue
        try:
            start = parse_iso_date(row["start_date"])
            end = parse_iso_date(row["end_date_exclusive"])
        except ValueError:
            add_issue(row_number, "invalid_booking_date")
            continue
        if start >= end:
            add_issue(row_number, "invalid_booking_interval")
            continue
        status = row["status"].lower()
        if status not in STATUSES:
            add_issue(row_number, "unknown_booking_status")
            continue
        season_start, season_end = availability[vessel]
        if start < season_start or end > season_end:
            add_issue(row_number, "booking_outside_season")
            continue
        key = (vessel, start, end, status)
        if key in seen_bookings:
            add_issue(row_number, "duplicate_booking_row", str(seen_bookings[key]))
            continue
        seen_bookings[key] = row_number
        accepted_bookings.append({
            "row_number": row_number,
            "vessel_code": vessel,
            "start": start,
            "end": end,
            "status": status,
        })
        counts_by_vessel_month[(vessel, month_key(start))][f"{status}_booking_starts"] += 1

    confirmed_by_vessel: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for booking in accepted_bookings:
        if booking["status"] == "confirmed":
            confirmed_by_vessel[booking["vessel_code"]].append(booking)

    occupied_days: dict[str, dict[date, list[int]]] = defaultdict(lambda: defaultdict(list))
    for vessel, records in confirmed_by_vessel.items():
        for booking in records:
            current = booking["start"]
            while current < booking["end"]:
                occupied_days[vessel][current].append(booking["row_number"])
                current += timedelta(days=1)

    conflict_days: dict[str, set[date]] = defaultdict(set)
    overlap_pairs: dict[str, set[tuple[int, int]]] = defaultdict(set)
    for vessel, days in occupied_days.items():
        for day, row_numbers in days.items():
            if len(row_numbers) > 1:
                conflict_days[vessel].add(day)
                ordered = sorted(set(row_numbers))
                for index, row_number in enumerate(ordered):
                    for related_row in ordered[index + 1:]:
                        overlap_pairs[vessel].add((row_number, related_row))
    for pairs in overlap_pairs.values():
        for first_row, second_row in sorted(pairs):
            add_issue(first_row, "overlapping_confirmed_bookings", str(second_row))
            add_issue(second_row, "overlapping_confirmed_bookings", str(first_row))

    monthly_rows: list[dict[str, Any]] = []
    for vessel, (season_start, season_end) in sorted(availability.items()):
        available_by_month = month_days(season_start, season_end)
        booked_by_month: Counter[str] = Counter()
        conflict_by_month: Counter[str] = Counter()
        for day in occupied_days.get(vessel, {}):
            booked_by_month[month_key(day)] += 1
        for day in conflict_days.get(vessel, set()):
            conflict_by_month[month_key(day)] += 1

        for month, available_days in sorted(available_by_month.items()):
            counts = counts_by_vessel_month[(vessel, month)]
            booked_days = booked_by_month[month]
            utilization = (Decimal(booked_days) * Decimal("100") / Decimal(available_days)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            safe_vessel, _ = neutralize_for_spreadsheet(vessel)
            monthly_rows.append({
                "vessel_code": safe_vessel,
                "month": month,
                "available_days": available_days,
                "booked_days": booked_days,
                "utilization_pct": format(utilization, ".2f"),
                "confirmed_booking_starts": counts["confirmed_booking_starts"],
                "cancelled_booking_starts": counts["cancelled_booking_starts"],
                "inquiry_starts": counts["inquiry_booking_starts"],
                "overlap_conflict_days": conflict_by_month[month],
            })

    report_path = output_dir / "monthly_report.csv"
    issues_path = output_dir / "issues.csv"
    summary_path = output_dir / "summary.json"
    write_csv(report_path, REPORT_FIELDS, monthly_rows)
    write_csv(issues_path, ("row_number", "related_row_numbers", "code"), issues)

    summary = {
        "availability_file": availability_path.name,
        "availability_sha256": sha256_file(availability_path),
        "bookings_file": bookings_path.name,
        "bookings_sha256": sha256_file(bookings_path),
        "vessel_count": len(availability),
        "input_availability_rows": len(availability_rows),
        "input_booking_rows": len(booking_rows),
        "accepted_booking_rows": len(accepted_bookings),
        "confirmed_booking_count": sum(1 for x in accepted_bookings if x["status"] == "confirmed"),
        "cancelled_booking_count": sum(1 for x in accepted_bookings if x["status"] == "cancelled"),
        "inquiry_count": sum(1 for x in accepted_bookings if x["status"] == "inquiry"),
        "issue_counts": dict(sorted(issue_counts.items())),
        "monthly_report_rows": len(monthly_rows),
        "output_files": ["monthly_report.csv", "issues.csv", "summary.json"],
        "interval_semantics": "start_date inclusive; end_date_exclusive exclusive",
        "overlap_policy": "flag all involved rows; count each occupied calendar day once; never auto-resolve conflicts",
        "data_minimization": "strict input schemas reject all unapproved columns; no guest, contact, payment, deposit, tax or accounting fields accepted",
        "spreadsheet_safety": "vessel_code is apostrophe-neutralized in CSV output; this is mitigation only and must be tested in the target spreadsheet application",
        "limitations": [
            "Synthetic data only; not ready for real customer data.",
            "Availability assumes every day in the declared season is usable; maintenance/private-use blocks are not inferred.",
            "Bookings outside the declared season are flagged and excluded, not clipped.",
            "This is not a booking system, bookkeeping, tax advice, legal advice or revenue reconciliation.",
        ],
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthetic-only vessel availability and occupancy report.")
    parser.add_argument("--availability", required=True, type=Path)
    parser.add_argument("--bookings", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--delimiter", default=";", choices=(";", ",", "\t"))
    args = parser.parse_args()
    result = build_report(args.availability, args.bookings, args.output_dir, args.delimiter)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
