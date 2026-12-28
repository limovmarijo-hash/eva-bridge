from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from typing import Any

REQUIRED_FIELDS = ("datum", "oznaka_naloga", "kategorija", "opis", "iznos_eur")
OUTPUT_FIELDS = ("datum_iso", "iznos_eur_normalized", "quality_flags", "neutralized_fields", "extra_fields_raw")


def parse_date(value: str) -> date:
    text = (value or "").strip()
    if not text:
        raise ValueError("blank_date")
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    raise ValueError("invalid_date")


def parse_amount(value: str) -> Decimal:
    text = (value or "").replace("\u00a0", "").replace(" ", "").strip()
    if not text:
        raise ValueError("blank_amount")

    if "," in text and "." in text:
        if text.rfind(",") < text.rfind("."):
            raise ValueError("unsupported_ambiguous_amount")
        if not re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+,\d{1,2}", text):
            raise ValueError("invalid_amount_format")
        normalized = text.replace(".", "").replace(",", ".")
    elif "," in text:
        if not re.fullmatch(r"-?\d+(?:,\d{1,2})?", text):
            raise ValueError("invalid_amount_format")
        normalized = text.replace(",", ".")
    elif "." in text:
        if not re.fullmatch(r"-?\d+(?:\.\d{1,2})?", text):
            raise ValueError("invalid_amount_format")
        normalized = text
    else:
        if not re.fullmatch(r"-?\d+", text):
            raise ValueError("invalid_amount_format")
        normalized = text

    try:
        amount = Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError("invalid_amount_format") from exc
    if not amount.is_finite():
        raise ValueError("non_finite_amount")
    try:
        return amount.quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        # Keep oversized but syntactically valid input as a row-level issue;
        # do not let Decimal context precision abort the entire CSV batch.
        raise ValueError("amount_out_of_range") from exc


def _add_money_exact(left: Decimal, right: Decimal, precision: int) -> Decimal:
    """Add cent-quantized amounts without context rounding."""
    with localcontext() as context:
        context.prec = precision
        return left + right


def neutralize_for_spreadsheet(value: str) -> tuple[str, bool]:
    """Prefix risky untrusted text with an apostrophe for spreadsheet-facing CSV."""
    text = "" if value is None else str(value)
    # Unicode whitespace and BOMs can precede formula markers or control characters.
    probe = text.lstrip().lstrip("\ufeff").lstrip()
    leading_control = re.match(r"^(?:\ufeff|[^\S\t\r\n])*[\t\r\n]", text)
    if (probe and probe[0] in "=+-@") or leading_control:
        return "'" + text, True
    return text, False


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, delimiter=";", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _reject_output_directory_redirects(output_dir: Path) -> None:
    """Reject lexical traversal and existing symlink/junction components.

    This is a defensive preflight, not a race-free filesystem sandbox.
    """
    supplied = Path(os.fspath(output_dir))
    if os.pardir in supplied.parts:
        raise ValueError("output_directory_path_traversal_rejected")
    absolute = Path(os.path.abspath(os.fspath(supplied)))
    current = Path(absolute.anchor)
    for component in absolute.parts[1:]:
        current = current / component
        is_junction = getattr(current, "is_junction", None)
        if current.is_symlink() or (is_junction is not None and is_junction()):
            raise ValueError("output_directory_path_link_rejected")


def clean_csv(input_path: Path, output_dir: Path, delimiter: str = ";") -> dict[str, Any]:
    input_path = input_path.resolve()
    _reject_output_directory_redirects(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _reject_output_directory_redirects(output_dir)
    output_dir = output_dir.resolve()
    output_paths = tuple(
        output_dir / name for name in ("cleaned.csv", "issues.csv", "summary.json")
    )
    for output_path in output_paths:
        # Resolve aliases and also detect hard links: writing any output over
        # the source would violate the pilot's source-preservation guarantee.
        if output_path.resolve() == input_path or (
            output_path.exists() and output_path.samefile(input_path)
        ):
            raise ValueError("input_output_path_collision")
    input_bytes = input_path.read_bytes()
    input_hash = hashlib.sha256(input_bytes).hexdigest()
    # Each accepted amount has at most 28 significant digits (26 integer
    # digits plus cents). The number of CSV rows cannot exceed the input byte
    # count, so this precision safely covers every exact aggregate without
    # changing the process-wide Decimal context.
    aggregate_precision = 28 + len(str(max(1, len(input_bytes))))

    with input_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValueError("duplicate_column_names")
        missing = [field for field in REQUIRED_FIELDS if field not in headers]
        if missing:
            raise ValueError("missing_required_columns:" + ",".join(missing))
        collisions = [field for field in OUTPUT_FIELDS if field in headers]
        if collisions:
            raise ValueError("input_uses_reserved_output_columns:" + ",".join(collisions))

        safe_header_map = {
            field: neutralize_for_spreadsheet(field)[0] for field in headers
        }
        safe_headers = list(safe_header_map.values())
        if len(safe_headers) != len(set(safe_headers)):
            raise ValueError("spreadsheet_safe_header_collision")
        formula_neutralized_headers = sum(
            safe_header_map[field] != field for field in headers
        )

        cleaned_rows: list[dict[str, Any]] = []
        issues: list[dict[str, Any]] = []
        issue_counts: Counter[str] = Counter()
        seen_order_ids: set[str] = set()
        duplicate_order_ids: set[str] = set()
        monthly: dict[str, dict[str, Any]] = defaultdict(lambda: {"amount": Decimal("0.00"), "rows": 0})
        categories: dict[str, dict[str, Any]] = defaultdict(lambda: {"amount": Decimal("0.00"), "rows": 0})
        valid_date_rows = valid_amount_rows = rows_in_monthly_totals = total_rows = 0
        neutralized_cells = 0
        all_valid_amounts = Decimal("0.00")

        for row_number, row in enumerate(reader, start=2):
            extra_values = row.pop(None, []) or []
            if not any((value or "").strip() for key, value in row.items() if key is not None) and not extra_values:
                continue
            total_rows += 1
            original = {field: (row.get(field) or "") for field in headers}
            flags: list[str] = []

            def add_issue(field: str, code: str, value: str) -> None:
                safe_value, neutralized = neutralize_for_spreadsheet(value)
                flags.append(code)
                issues.append({
                    "row_number": row_number,
                    "field": field,
                    "code": code,
                    "original_value": safe_value,
                    "original_value_sha256": hashlib.sha256((value or "").encode("utf-8")).hexdigest(),
                    "neutralized_for_spreadsheet": str(neutralized).lower(),
                })
                issue_counts[code] += 1

            order_id = original["oznaka_naloga"].strip()
            if not order_id:
                add_issue("oznaka_naloga", "blank_order_id", original["oznaka_naloga"])
            elif order_id in seen_order_ids:
                duplicate_order_ids.add(order_id)
                add_issue("oznaka_naloga", "duplicate_order_id", original["oznaka_naloga"])
            else:
                seen_order_ids.add(order_id)

            parsed_date = None
            try:
                parsed_date = parse_date(original["datum"])
                valid_date_rows += 1
            except ValueError as exc:
                add_issue("datum", str(exc), original["datum"])

            parsed_amount = None
            try:
                parsed_amount = parse_amount(original["iznos_eur"])
                valid_amount_rows += 1
                all_valid_amounts = _add_money_exact(
                    all_valid_amounts, parsed_amount, aggregate_precision
                )
            except ValueError as exc:
                add_issue("iznos_eur", str(exc), original["iznos_eur"])

            if extra_values:
                add_issue("extra_fields", "unexpected_extra_columns", json.dumps(extra_values, ensure_ascii=False))

            if parsed_date is not None and parsed_amount is not None:
                month = parsed_date.strftime("%Y-%m")
                monthly[month]["amount"] = _add_money_exact(
                    monthly[month]["amount"], parsed_amount, aggregate_precision
                )
                monthly[month]["rows"] += 1
                category = original["kategorija"].strip()
                categories[category]["amount"] = _add_money_exact(
                    categories[category]["amount"], parsed_amount, aggregate_precision
                )
                categories[category]["rows"] += 1
                rows_in_monthly_totals += 1

            cleaned: dict[str, Any] = {}
            neutralized_fields: list[str] = []
            for field in headers:
                value = original[field]
                # Valid dates and valid numeric amounts are intentional data, not untrusted formula text.
                if (field == "datum" and parsed_date is not None) or (field == "iznos_eur" and parsed_amount is not None):
                    safe_value, neutralized = value, False
                else:
                    safe_value, neutralized = neutralize_for_spreadsheet(value)
                cleaned[field] = safe_value
                if neutralized:
                    neutralized_fields.append(safe_header_map[field])
                    neutralized_cells += 1

            cleaned["datum_iso"] = parsed_date.isoformat() if parsed_date else ""
            cleaned["iznos_eur_normalized"] = format(parsed_amount, ".2f") if parsed_amount is not None else ""
            cleaned["quality_flags"] = ";".join(flags)
            cleaned["neutralized_fields"] = ";".join(neutralized_fields)
            cleaned["extra_fields_raw"] = json.dumps(extra_values, ensure_ascii=False) if extra_values else ""
            output_row = {
                safe_header_map[field]: cleaned[field] for field in headers
            }
            output_row.update({field: cleaned[field] for field in OUTPUT_FIELDS})
            cleaned_rows.append(output_row)

    cleaned_path = output_dir / "cleaned.csv"
    issues_path = output_dir / "issues.csv"
    summary_path = output_dir / "summary.json"
    _write_csv(cleaned_path, safe_headers + list(OUTPUT_FIELDS), cleaned_rows)
    _write_csv(issues_path, [
        "row_number", "field", "code", "original_value",
        "original_value_sha256", "neutralized_for_spreadsheet",
    ], issues)

    summary = {
        "source_file_name": input_path.name,
        "input_sha256": input_hash,
        "total_rows": total_rows,
        "valid_date_rows": valid_date_rows,
        "valid_amount_rows": valid_amount_rows,
        "rows_in_monthly_totals": rows_in_monthly_totals,
        "sum_of_all_valid_amounts_eur": format(all_valid_amounts, ".2f"),
        "monthly_totals": {
            month: {"amount_eur": format(values["amount"], ".2f"), "row_count": values["rows"]}
            for month, values in sorted(monthly.items())
        },
        "category_totals": {
            category: {"amount_eur": format(values["amount"], ".2f"), "row_count": values["rows"]}
            for category, values in sorted(categories.items())
        },
        "issue_counts": dict(sorted(issue_counts.items())),
        "duplicate_order_ids": sorted(duplicate_order_ids),
        "formula_neutralized_cells": neutralized_cells,
        "formula_neutralized_headers": formula_neutralized_headers,
        "formula_neutralization_policy": "Prefix apostrophe when untrusted text begins with =, +, -, @ after leading Unicode whitespace or BOM, or has a leading tab/CR/LF after optional whitespace or BOM. Valid parsed dates and numeric amounts remain unchanged. The source file is preserved and identified by SHA-256.",
        "output_files": ["cleaned.csv", "issues.csv", "summary.json"],
        "assumptions": {
            "accepted_date_formats": ["YYYY-MM-DD", "DD.MM.YYYY"],
            "accepted_amount_formats": ["1234", "1234.56", "1234,56", "1.234,56"],
            "duplicate_policy": "flag only; never delete automatically",
            "invalid_value_policy": "preserve source file; safe CSV gets a neutralized representation where needed; normalized field remains blank",
            "monthly_totals_policy": "include only rows with both valid date and valid amount",
        },
        "limitations": [
            "This is a technical data-cleaning demonstration, not bookkeeping, tax advice, audit, or financial advice.",
            "No unknown value is inferred, invented, or silently repaired.",
            "Only synthetic data should be used in this pilot.",
            "Apostrophe neutralization is a mitigation; verify behavior in the target spreadsheet application before real client delivery.",
        ],
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Conservative Excel/CSV cleanup pilot; CSV input only.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--delimiter", default=";", choices=(";", ",", "\t"))
    args = parser.parse_args()
    summary = clean_csv(args.input, args.output_dir, args.delimiter)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
