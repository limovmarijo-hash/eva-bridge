"""Cross-day stability audit for the preregistered Project 2 cycle-268 report.

Training-only descriptive aggregation. No parameter selection, tuning, holdout
access, strategy promotion, or market-data retention.
"""
from __future__ import annotations

import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from project2_linear_training_sequence_audit import archive_specs

SYMBOLS = ("BTCUSDT", "SOLUSDT")
FEATURES = ("microprice_displacement", "five_level_depth_imbalance")
LATENCIES = ("100ms", "250ms", "500ms")
HORIZONS = ("1000ms", "5000ms", "30000ms")
CONTROLS = ("random_direction_control", "always_long_control")


class AuditError(ValueError):
    """Raised when the cycle-268 report fails provenance or schema checks."""


def _decimal(value: Any, field: str) -> Decimal:
    if not isinstance(value, str):
        raise AuditError(f"decimal_field_must_be_string:{field}")
    try:
        result = Decimal(value)
    except InvalidOperation:
        raise AuditError(f"invalid_decimal_field:{field}") from None
    if not result.is_finite():
        raise AuditError(f"non_finite_decimal_field:{field}")
    return result


def build_audit(report: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(report, dict):
        raise AuditError("report_must_be_object")
    if report.get("status") != "TRAINING_BOOK_PRESSURE_MARKOUTS_COMPLETED":
        raise AuditError("unexpected_cycle268_report_status")
    if report.get("archives_processed") != 8:
        raise AuditError("cycle268_must_process_exactly_eight_archives")
    archives = report.get("archives")
    if not isinstance(archives, list) or len(archives) != 8:
        raise AuditError("cycle268_archive_inventory_incomplete")

    expected = {
        (item["symbol"], item["date"]): item
        for item in archive_specs()
    }
    observed: dict[tuple[str, str], dict[str, Any]] = {}
    for archive in archives:
        if not isinstance(archive, dict):
            raise AuditError("archive_record_must_be_object")
        key = (archive.get("symbol"), archive.get("date_utc"))
        if key not in expected or key in observed:
            raise AuditError("unexpected_or_duplicate_archive_identity")
        spec = expected[key]
        if archive.get("archive_bytes") != spec["expected_size"]:
            raise AuditError("archive_size_does_not_match_cycle255_pin")
        if archive.get("archive_sha256") != spec["expected_sha256"]:
            raise AuditError("archive_sha256_does_not_match_cycle255_pin")
        if archive.get("zip_crc_checked") is not True:
            raise AuditError("archive_zip_crc_not_verified")
        if not isinstance(archive.get("diagnostic"), dict):
            raise AuditError("archive_diagnostic_missing")
        observed[key] = archive
    if set(observed) != set(expected):
        raise AuditError("cycle268_archive_identity_set_incomplete")

    cells = []
    for symbol in SYMBOLS:
        symbol_archives = [observed[(symbol, day)] for day in sorted(
            item["date"] for item in archive_specs() if item["symbol"] == symbol
        )]
        for feature in FEATURES:
            for latency in LATENCIES:
                for horizon in HORIZONS:
                    samples_total = 0
                    signal_weighted = Decimal(0)
                    random_weighted = Decimal(0)
                    long_weighted = Decimal(0)
                    day_rows = []
                    for archive in symbol_archives:
                        try:
                            cell = archive["diagnostic"]["latency_scenarios"][latency][feature]["horizons"][horizon]
                            signal = cell["signal"]
                            random = cell["random_direction_control"]
                            always_long = cell["always_long_control"]
                        except (KeyError, TypeError):
                            raise AuditError("required_diagnostic_cell_missing") from None
                        samples = signal.get("samples")
                        if type(samples) is not int or samples <= 0:
                            raise AuditError("invalid_signal_sample_count")
                        if random.get("samples") != samples or always_long.get("samples") != samples:
                            raise AuditError("control_sample_count_mismatch")
                        signal_mean = _decimal(signal.get("gross_mean_bp"), "signal.gross_mean_bp")
                        random_mean = _decimal(random.get("gross_mean_bp"), "random.gross_mean_bp")
                        long_mean = _decimal(always_long.get("gross_mean_bp"), "always_long.gross_mean_bp")
                        samples_total += samples
                        signal_weighted += signal_mean * samples
                        random_weighted += random_mean * samples
                        long_weighted += long_mean * samples
                        day_rows.append({
                            "date_utc": archive["date_utc"],
                            "samples": samples,
                            "signal_gross_mean_bp": str(signal_mean),
                            "random_control_gross_mean_bp": str(random_mean),
                            "always_long_gross_mean_bp": str(long_mean),
                        })
                    signal_mean = signal_weighted / samples_total
                    random_mean = random_weighted / samples_total
                    long_mean = long_weighted / samples_total
                    cells.append({
                        "symbol": symbol,
                        "feature": feature,
                        "latency": latency,
                        "horizon": horizon,
                        "samples_total": samples_total,
                        "signal_gross_mean_bp": str(signal_mean),
                        "random_control_gross_mean_bp": str(random_mean),
                        "always_long_gross_mean_bp": str(long_mean),
                        "signal_excess_vs_random_bp": str(signal_mean - random_mean),
                        "signal_excess_vs_always_long_bp": str(signal_mean - long_mean),
                        "signal_net_after_fixed_24bp_hurdle": str(signal_mean - Decimal("24")),
                        "positive_training_days": sum(
                            Decimal(row["signal_gross_mean_bp"]) > 0 for row in day_rows
                        ),
                        "negative_training_days": sum(
                            Decimal(row["signal_gross_mean_bp"]) < 0 for row in day_rows
                        ),
                        "daily_results": day_rows,
                    })
    return {
        "schema_version": 1,
        "status": "TRAINING_CROSS_DAY_STABILITY_AUDIT_COMPLETED",
        "source_status": report["status"],
        "archives_processed": 8,
        "symbols": list(SYMBOLS),
        "features": list(FEATURES),
        "latencies": list(LATENCIES),
        "horizons": list(HORIZONS),
        "cell_count": len(cells),
        "method": "Sample-weighted descriptive means across the four pinned training days; controls use identical per-archive samples.",
        "interpretation": "Training-only falsification audit. Positive gross markout is not net profitability; the fixed 24 bp hurdle is unchanged. No tuning, holdout access, or strategy promotion.",
        "cells": cells,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.input.read_text(encoding="utf-8"))
    audit = build_audit(report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": audit["status"],
        "archives_processed": audit["archives_processed"],
        "cell_count": audit["cell_count"],
        "output": str(args.output),
    }, sort_keys=True))
    return 0 if audit["cell_count"] == 36 else 2


if __name__ == "__main__":
    raise SystemExit(main())
