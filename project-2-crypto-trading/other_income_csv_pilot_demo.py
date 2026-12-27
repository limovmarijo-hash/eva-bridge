"""Deterministic, synthetic-only Excel/CSV cleanup pilot demonstration.

No customer data, network access, accounting, or tax calculations are involved.
Possible duplicates and invalid values are flagged, never silently corrected.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable

INPUT_FIELDS = ("datum", "oznaka_naloga", "kategorija", "opis", "iznos_eur")
OUTPUT_FIELDS = (
    "izvorni_red",
    "datum",
    "oznaka_naloga",
    "kategorija",
    "opis",
    "iznos_eur",
    "status",
)
SUMMARY_FIELDS = ("mjesec", "broj_ukljucenih_redova", "ukupno_eur")


def synthetic_rows() -> list[dict[str, str]]:
    """Return fixed fictional rows, including three deliberately bad cases."""
    return [
        {"datum": "2026-11-03", "oznaka_naloga": "N-100", "kategorija": "servis", "opis": "Izmisljena stavka A", "iznos_eur": "120.00"},
        {"datum": "2026-11-03", "oznaka_naloga": "N-100", "kategorija": "servis", "opis": "Izmisljena stavka A", "iznos_eur": "120.00"},
        {"datum": "2026-11-03", "oznaka_naloga": "N-100", "kategorija": "materijal", "opis": "Dodatna stavka istog naloga", "iznos_eur": "25.00"},
        {"datum": "2026-11-18", "oznaka_naloga": "N-101", "kategorija": "materijal", "opis": "Prazan iznos", "iznos_eur": ""},
        {"datum": "31-11-2026", "oznaka_naloga": "N-102", "kategorija": "ostalo", "opis": "Neispravan datum", "iznos_eur": "15.00"},
        {"datum": "2026-12-02", "oznaka_naloga": "N-103", "kategorija": "servis", "opis": "Izmisljena stavka B", "iznos_eur": "80.50"},
    ]


def write_csv(path: Path, fieldnames: tuple[str, ...], rows: Iterable[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def _valid_amount(raw: str) -> Decimal | None:
    try:
        value = Decimal(raw.strip())
    except (InvalidOperation, AttributeError):
        return None
    if not value.is_finite():
        return None
    try:
        cents = value.quantize(Decimal("0.01"))
    except InvalidOperation:
        return None
    # Never silently round source values that contain non-zero fractional cents.
    if value != cents:
        return None
    return cents


def process_csv(source: Path, cleaned: Path, summary: Path) -> dict[str, int]:
    """Normalize safe fields and produce a summary excluding every flagged row."""
    totals: dict[str, Decimal] = defaultdict(Decimal)
    counts: dict[str, int] = defaultdict(int)
    seen_fingerprints: set[tuple[str, str, str, str, str]] = set()
    output: list[dict[str, str]] = []
    flagged = 0

    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != INPUT_FIELDS:
            raise ValueError("Neocekivani ili nepotpuni CSV stupci.")
        for line_number, raw in enumerate(reader, start=2):
            issues: list[str] = []
            raw_id = (raw.get("oznaka_naloga") or "").strip()
            normalized_id = raw_id.casefold()
            raw_date = (raw.get("datum") or "").strip()
            raw_amount = (raw.get("iznos_eur") or "").strip()

            try:
                parsed_date = date.fromisoformat(raw_date)
                normalized_date = parsed_date.isoformat()
                month = parsed_date.strftime("%Y-%m")
            except ValueError:
                normalized_date = raw_date
                month = ""
                issues.append("NEISPRAVAN_DATUM")

            amount = _valid_amount(raw_amount) if raw_amount else None
            if amount is None:
                issues.append("NEDOSTAJE_ILI_NEISPRAVAN_IZNOS")
            if not normalized_id:
                issues.append("NEDOSTAJE_OZNAKA_NALOGA")

            # A repeated order ID can represent legitimate multiple line items.
            # Exclude only a repeated normalized full-row fingerprint.
            fingerprint = (
                normalized_date,
                normalized_id,
                (raw.get("kategorija") or "").strip().casefold(),
                (raw.get("opis") or "").strip().casefold(),
                str(amount) if amount is not None else raw_amount.casefold(),
            )
            if fingerprint in seen_fingerprints:
                issues.append("MOGUCI_DUPLIKAT")
            else:
                seen_fingerprints.add(fingerprint)

            if issues:
                flagged += 1
            else:
                totals[month] += amount
                counts[month] += 1

            output.append({
                "izvorni_red": str(line_number),
                "datum": normalized_date,
                "oznaka_naloga": raw_id,
                "kategorija": (raw.get("kategorija") or "").strip(),
                "opis": (raw.get("opis") or "").strip(),
                "iznos_eur": f"{amount:.2f}" if amount is not None else raw_amount,
                "status": "OK" if not issues else ";".join(issues),
            })

    write_csv(cleaned, OUTPUT_FIELDS, output)
    summary_rows = [
        {"mjesec": month, "broj_ukljucenih_redova": str(counts[month]), "ukupno_eur": f"{totals[month]:.2f}"}
        for month in sorted(totals)
    ]
    write_csv(summary, SUMMARY_FIELDS, summary_rows)
    return {"ukupno_redova": len(output), "oznaceno_za_provjeru": flagged, "ukljuceno_u_sazetak": sum(counts.values())}


def export_xlsx(cleaned: Path, summary: Path, destination: Path) -> None:
    """Export the two CSV outputs to a review-friendly workbook.

    Text from the source is explicitly stored as text to prevent spreadsheet
    formula interpretation. Only validated numeric amounts are written as numbers.
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
    except ImportError as exc:
        raise RuntimeError("Za XLSX izvoz potreban je paket openpyxl.") from exc

    def read_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return list(reader.fieldnames or ()), list(reader)

    cleaned_fields, cleaned_rows = read_rows(cleaned)
    summary_fields, summary_rows = read_rows(summary)
    workbook = Workbook()
    cleaned_sheet = workbook.active
    cleaned_sheet.title = "Ocisceno"
    summary_sheet = workbook.create_sheet("Sazetak")

    def populate(sheet, fields: list[str], rows: list[dict[str, str]], numeric_fields: set[str]) -> None:
        sheet.append(fields)
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        for row in rows:
            values = []
            for field in fields:
                raw = row.get(field, "")
                if field in numeric_fields and raw:
                    values.append(float(Decimal(raw)))
                else:
                    values.append(raw)
            sheet.append(values)
            for column_index, field in enumerate(fields, start=1):
                cell = sheet.cell(row=sheet.max_row, column=column_index)
                if field not in numeric_fields:
                    cell.data_type = "s"
                elif field in {"iznos_eur", "ukupno_eur"}:
                    cell.number_format = "0.00"
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for column in sheet.columns:
            letter = column[0].column_letter
            width = max((len(str(cell.value or "")) for cell in column), default=10)
            sheet.column_dimensions[letter].width = min(max(width + 2, 12), 42)

    populate(cleaned_sheet, cleaned_fields, cleaned_rows, {"izvorni_red"} )
    # Amounts on flagged rows remain text; only OK rows become numeric cells.
    amount_column = cleaned_fields.index("iznos_eur") + 1 if "iznos_eur" in cleaned_fields else None
    status_column = cleaned_fields.index("status") + 1 if "status" in cleaned_fields else None
    if amount_column and status_column:
        for row_index, row in enumerate(cleaned_rows, start=2):
            if row.get("status") == "OK" and row.get("iznos_eur"):
                cleaned_sheet.cell(row=row_index, column=amount_column).value = float(Decimal(row["iznos_eur"]))
                cleaned_sheet.cell(row=row_index, column=amount_column).number_format = "0.00"
    populate(summary_sheet, summary_fields, summary_rows, {"broj_ukljucenih_redova", "ukupno_eur"})
    destination.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(destination)


def run_demo(output_dir: Path) -> dict[str, int]:
    source = output_dir / "ulaz_sinteticki.csv"
    cleaned = output_dir / "izlaz_ocisceno.csv"
    summary = output_dir / "sazetak_po_mjesecu.csv"
    write_csv(source, INPUT_FIELDS, synthetic_rows())
    return process_csv(source, cleaned, summary)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("demo_csv_pilot"))
    parser.add_argument("--xlsx-output", type=Path, help="Neobavezna putanja za Excel izvještaj (.xlsx)")
    args = parser.parse_args()
    result = run_demo(args.output_dir)
    if args.xlsx_output:
        export_xlsx(
            args.output_dir / "izlaz_ocisceno.csv",
            args.output_dir / "sazetak_po_mjesecu.csv",
            args.xlsx_output,
        )
        print(f"XLSX izvještaj: {args.xlsx_output}")
    print("Samo sintetički podaci; izvorna datoteka ostaje neizmijenjena.")
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
