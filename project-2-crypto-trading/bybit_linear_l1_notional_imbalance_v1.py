"""Bybit Linear L1 notional-imbalance training diagnostic v1.

Historical/PAPER-only falsification experiment. Uses only the allowlisted
2026-12-26..2026-12-29 training archives. No strategy or PnL claim.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import tempfile
from decimal import Decimal
from pathlib import Path
from typing import Any

import bybit_linear_executable_markout_v1 as markout
from bybit_btc_daily_archive_audit import (
    SUPPORTED_SYMBOLS,
    archive_urls,
    audit_day_coverage,
    audit_orderbook_archive,
    download_archive,
)

TRAINING_DATES = markout.TRAINING_DATES
HORIZONS_MS = markout.HORIZONS_MS
LATENCY_SCENARIOS_MS = markout.LATENCY_SCENARIOS_MS
DECISION_INTERVAL_MS = markout.DECISION_INTERVAL_MS
DEFAULT_MAX_QUOTE_AGE_MS = markout.DEFAULT_MAX_QUOTE_AGE_MS
DEFAULT_NOTIONAL_USDT = markout.DEFAULT_NOTIONAL_USDT
ROUND_TRIP_FEE_SLIPPAGE_BP = markout.ROUND_TRIP_FEE_SLIPPAGE_BP


def compute_imbalance_markouts(
    date_utc: str,
    symbol: str,
    cts_values,
    best_bid_values,
    best_ask_values,
    best_bid_size_values,
    best_ask_size_values,
    latency_scenarios_ms: tuple[int, ...] = LATENCY_SCENARIOS_MS,
    max_quote_age_ms: int = DEFAULT_MAX_QUOTE_AGE_MS,
    notional_usdt: Decimal = DEFAULT_NOTIONAL_USDT,
) -> dict[str, Any]:
    """Test a predeclared L1 quote-notional imbalance signal without lookahead."""
    markout.validate_training_date(date_utc)
    if symbol not in SUPPORTED_SYMBOLS:
        raise ValueError("unsupported_bybit_linear_symbol")
    if (
        not isinstance(latency_scenarios_ms, (tuple, list))
        or not latency_scenarios_ms
        or any(type(value) is not int or value < 0 for value in latency_scenarios_ms)
        or len(set(latency_scenarios_ms)) != len(latency_scenarios_ms)
    ):
        raise ValueError("latency_scenarios_must_be_unique_nonnegative_integers")
    if type(max_quote_age_ms) is not int or max_quote_age_ms < 0:
        raise ValueError("max_quote_age_ms_must_be_nonnegative_integer")
    if not isinstance(notional_usdt, Decimal) or not notional_usdt.is_finite() or notional_usdt <= 0:
        raise ValueError("notional_must_be_positive_decimal")

    arrays = (cts_values, best_bid_values, best_ask_values, best_bid_size_values, best_ask_size_values)
    if len({len(values) for values in arrays}) != 1:
        raise ValueError("book_quote_arrays_misaligned")
    if any(type(value) is not int or value < 0 for value in cts_values):
        raise ValueError("invalid_book_cts_values")
    if any(cts_values[index] < cts_values[index - 1] for index in range(1, len(cts_values))):
        raise ValueError("book_cts_not_monotonic")

    day_start = int(dt.datetime.combine(
        dt.date.fromisoformat(date_utc), dt.time.min, tzinfo=dt.timezone.utc
    ).timestamp() * 1000)
    day_end = day_start + 86_400_000
    scenario_reports: dict[str, Any] = {}

    for latency_ms in latency_scenarios_ms:
        samples = {
            horizon: {
                "signal": [], "random_direction": [], "always_long": [],
                "exit_quote_rejected": 0, "exit_target_outside_utc_day": 0,
            }
            for horizon in HORIZONS_MS
        }
        decision_quote_rejected = 0
        decision_depth_rejected = 0
        zero_imbalance_decisions = 0
        entry_quote_rejected = 0
        entry_depth_rejected = 0
        entry_target_outside_utc_day = 0
        eligible_decisions = 0
        feature_values: list[Decimal] = []

        # Evaluate UTC-minute boundaries in [day_start, day_end): include 00:00,
        # exclude the next day's 00:00, and keep every target inside this UTC day.
        for decision_ms in range(day_start, day_end, DECISION_INTERVAL_MS):
            bucket_start = decision_ms
            decision_quote = markout.select_quote(
                cts_values, best_bid_values, best_ask_values,
                best_bid_size_values, best_ask_size_values,
                decision_ms, max_quote_age_ms,
            )
            if decision_quote is None:
                decision_quote_rejected += 1
                continue
            if not markout.quote_supports_notional(decision_quote, notional_usdt):
                decision_depth_rejected += 1
                continue

            bid_notional = decision_quote["best_bid"] * decision_quote["best_bid_size"]
            ask_notional = decision_quote["best_ask"] * decision_quote["best_ask_size"]
            total_notional = bid_notional + ask_notional
            if not total_notional.is_finite() or total_notional <= 0:
                decision_depth_rejected += 1
                continue
            imbalance = (bid_notional - ask_notional) / total_notional
            if imbalance == 0:
                zero_imbalance_decisions += 1
                continue
            signal_direction = 1 if imbalance > 0 else -1

            entry_target_ms = decision_ms + latency_ms
            if entry_target_ms >= day_end:
                entry_target_outside_utc_day += 1
                continue
            entry = markout.select_quote(
                cts_values, best_bid_values, best_ask_values,
                best_bid_size_values, best_ask_size_values,
                entry_target_ms, max_quote_age_ms,
            )
            if entry is None:
                entry_quote_rejected += 1
                continue
            if not markout.quote_supports_notional(entry, notional_usdt):
                entry_depth_rejected += 1
                continue

            eligible_decisions += 1
            feature_values.append(imbalance)
            random_direction = markout.deterministic_random_direction(
                date_utc, symbol, bucket_start
            )
            for horizon in HORIZONS_MS:
                group = samples[horizon]
                exit_target_ms = entry_target_ms + horizon
                if exit_target_ms >= day_end:
                    group["exit_target_outside_utc_day"] += 1
                    continue
                exit_quote = markout.select_quote(
                    cts_values, best_bid_values, best_ask_values,
                    best_bid_size_values, best_ask_size_values,
                    exit_target_ms, max_quote_age_ms,
                )
                if exit_quote is None:
                    group["exit_quote_rejected"] += 1
                    continue
                group["signal"].append(
                    markout.executable_markout_bp(signal_direction, entry, exit_quote)
                )
                group["random_direction"].append(
                    markout.executable_markout_bp(random_direction, entry, exit_quote)
                )
                group["always_long"].append(
                    markout.executable_markout_bp(1, entry, exit_quote)
                )

        horizon_report = {}
        for horizon, group in samples.items():
            horizon_report[f"{horizon}ms"] = {
                "signal": markout._stats(group["signal"]),
                "random_direction": markout._stats(group["random_direction"]),
                "always_long": markout._stats(group["always_long"]),
                "exit_quote_rejected": group["exit_quote_rejected"],
                "exit_target_outside_utc_day": group["exit_target_outside_utc_day"],
            }
        scenario_reports[f"{latency_ms}ms"] = {
            "decision_quote_rejected": decision_quote_rejected,
            "decision_depth_rejected": decision_depth_rejected,
            "zero_imbalance_decisions": zero_imbalance_decisions,
            "entry_quote_rejected": entry_quote_rejected,
            "entry_depth_rejected": entry_depth_rejected,
            "entry_target_outside_utc_day": entry_target_outside_utc_day,
            "eligible_decisions": eligible_decisions,
            "feature_imbalance_mean": (
                round(float(sum(feature_values, Decimal(0)) / Decimal(len(feature_values))), 8)
                if feature_values else None
            ),
            "horizons": horizon_report,
        }

    return {
        "signal_definition": (
            "sign((best_bid * best_bid_size - best_ask * best_ask_size) / "
            "(best_bid * best_bid_size + best_ask * best_ask_size))"
        ),
        "decision_rule": (
            "one UTC-minute boundary; use last validated book quote at or before decision; "
            "no lookahead; require both sides >=100 USDT at decision and entry"
        ),
        "latency_scenarios_ms": list(latency_scenarios_ms),
        "horizons_ms": list(HORIZONS_MS),
        "max_quote_age_ms": max_quote_age_ms,
        "entry_notional_gate_usdt_each_side": str(notional_usdt),
        "round_trip_fee_slippage_hurdle_bp": str(ROUND_TRIP_FEE_SLIPPAGE_BP),
        "controls": ["deterministic_random_direction", "always_long"],
        "sample_overlap": "one decision per UTC minute; maximum horizon 30 seconds; no overlapping decision windows",
        "latency_scenarios": scenario_reports,
        "limitations": (
            "displayed L1 size is not a fill guarantee; no queue, market impact, passive fill, "
            "or realized PnL simulation; this is a training-only falsification diagnostic"
        ),
    }


def run_diagnostic(
    date_utc: str,
    symbol: str,
    timeout: float = 180.0,
    max_quote_age_ms: int = DEFAULT_MAX_QUOTE_AGE_MS,
    notional_usdt: Decimal = DEFAULT_NOTIONAL_USDT,
) -> dict[str, Any]:
    markout.validate_training_date(date_utc)
    if symbol not in SUPPORTED_SYMBOLS:
        raise ValueError("unsupported_bybit_linear_symbol")
    _, book_url = archive_urls(date_utc, symbol)
    report: dict[str, Any] = {
        "schema_version": 1,
        "date_utc": date_utc,
        "symbol": symbol,
        "scope": "same-venue Bybit Linear L1 quote-notional imbalance training diagnostic",
        "overall_status": "REVIEW_REQUIRED",
        "archives": {},
    }
    with tempfile.TemporaryDirectory(prefix=f"eva-bybit-l1-imbalance-{symbol.lower()}-") as directory:
        book_path = Path(directory) / "orderbook.data.zip"
        report["archives"]["orderbook_download"] = download_archive(book_url, book_path, timeout)
        book = audit_orderbook_archive(book_path, symbol, collect_quotes=True)
        ts_values = book.pop("_clock_ts_values")
        cts_values = book.pop("_clock_cts_values")
        best_bid = book.pop("_best_bid_values")
        best_ask = book.pop("_best_ask_values")
        best_bid_size = book.pop("_best_bid_size_values")
        best_ask_size = book.pop("_best_ask_size_values")
        coverage = audit_day_coverage(date_utc, {}, book)
        ts_monotonic = all(ts_values[index] >= ts_values[index - 1] for index in range(1, len(ts_values)))
        cts_monotonic = all(cts_values[index] >= cts_values[index - 1] for index in range(1, len(cts_values)))
        quote_arrays_aligned = (
            len(ts_values) == len(cts_values) == len(best_bid) == len(best_ask)
            == len(best_bid_size) == len(best_ask_size)
        )
        book_ok = (
            book.get("schema_observed") is True
            and book.get("zip_crc_checked") is True
            and book.get("message_count", 0) > 0
            and book.get("parse_errors", 0) == 0
            and book.get("symbol_mismatches", 0) == 0
            and book.get("missing_fields", 0) == 0
            and book.get("timestamp_regressions", 0) == 0
            and book.get("cts_regressions", 0) == 0
            and book.get("update_id_regressions", 0) == 0
            and book.get("sequence_regressions", 0) == 0
            and book.get("message_types", {}).get("snapshot", 0) > 0
            and book.get("message_types", {}).get("delta", 0) > 0
            and book.get("book_replay_errors", 0) == 0
            and book.get("book_replay_applied", 0) == book.get("message_count", 0)
            and book.get("book_replay_synced") is True
            and coverage.get("book_ts_coverage_ok") is True
            and coverage.get("book_cts_coverage_ok") is True
            and ts_monotonic and cts_monotonic and quote_arrays_aligned
        )
        report["archives"]["orderbook_audit"] = book
        report["day_coverage"] = coverage
        report["orderbook_stream_basic_checks_passed"] = book_ok
        report["global_book_clock_checks"] = {
            "ts_monotonic_across_all_zip_members": ts_monotonic,
            "cts_monotonic_across_all_zip_members": cts_monotonic,
            "quote_arrays_aligned_with_book_events": quote_arrays_aligned,
            "validated_quote_states": len(best_bid),
        }
        if not book_ok:
            return report
        report["diagnostic"] = compute_imbalance_markouts(
            date_utc, symbol, cts_values, best_bid, best_ask,
            best_bid_size, best_ask_size, LATENCY_SCENARIOS_MS,
            max_quote_age_ms, notional_usdt,
        )
        if all(
            report["diagnostic"]["latency_scenarios"][f"{latency}ms"]["horizons"][f"{horizon}ms"]["signal"]["samples"] > 0
            for latency in LATENCY_SCENARIOS_MS for horizon in HORIZONS_MS
        ):
            report["overall_status"] = "L1_NOTIONAL_IMBALANCE_DIAGNOSTIC_OK"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True, help="Allowlisted UTC training date")
    parser.add_argument("--symbol", required=True, choices=sorted(SUPPORTED_SYMBOLS))
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run_diagnostic(args.date, args.symbol, args.timeout)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "date_utc": report["date_utc"],
        "symbol": report["symbol"],
        "overall_status": report["overall_status"],
        "orderbook_stream_basic_checks_passed": report.get("orderbook_stream_basic_checks_passed"),
        "output": str(args.output),
    }, sort_keys=True))
    return 0 if report["overall_status"] == "L1_NOTIONAL_IMBALANCE_DIAGNOSTIC_OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
