"""Bybit Linear top-of-book executable-side markout diagnostic v1.

Historical/PAPER research only. This is not a strategy simulator or PnL engine.
The fixed training-date allowlist deliberately excludes the 2026-12-30 candidate
holdout and the later 2026-12-31 data-quality-only day.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import gzip
import hashlib
import json
import math
import statistics
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from bybit_btc_daily_archive_audit import (
    SUPPORTED_SYMBOLS,
    _decimal,
    archive_urls,
    audit_day_coverage,
    audit_orderbook_archive,
    audit_trade_archive,
    download_archive,
)

TRAINING_DATES = frozenset({
    "2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29",
})
HORIZONS_MS = (1_000, 5_000, 30_000)
DECISION_INTERVAL_MS = 60_000
LATENCY_SCENARIOS_MS = (100, 250, 500)
DEFAULT_MAX_QUOTE_AGE_MS = 250
DEFAULT_NOTIONAL_USDT = Decimal("100")
ROUND_TRIP_FEE_SLIPPAGE_BP = Decimal("24")


def validate_training_date(date_utc: str) -> dt.date:
    try:
        day = dt.date.fromisoformat(date_utc)
    except (TypeError, ValueError) as exc:
        raise ValueError("training_date_must_be_allowlisted_iso_utc_date") from exc
    if day.isoformat() != date_utc or date_utc not in TRAINING_DATES:
        raise ValueError("training_date_must_be_allowlisted_iso_utc_date")
    return day


def select_quote(
    cts_values, best_bid_values, best_ask_values,
    best_bid_size_values, best_ask_size_values,
    target_ms: int, max_age_ms: int = DEFAULT_MAX_QUOTE_AGE_MS,
) -> dict[str, Any] | None:
    """Select the last validated quote at or before target; never look ahead."""
    if type(target_ms) is not int or type(max_age_ms) is not int or max_age_ms < 0:
        raise ValueError("invalid_quote_time_or_age")
    lengths = {
        len(cts_values), len(best_bid_values), len(best_ask_values),
        len(best_bid_size_values), len(best_ask_size_values),
    }
    if len(lengths) != 1:
        raise ValueError("book_quote_arrays_misaligned")
    index = bisect.bisect_right(cts_values, target_ms) - 1
    if index < 0:
        return None
    age_ms = target_ms - cts_values[index]
    if age_ms < 0 or age_ms > max_age_ms:
        return None
    return {
        "cts_ms": int(cts_values[index]),
        "age_ms": int(age_ms),
        "best_bid": Decimal(str(best_bid_values[index])),
        "best_ask": Decimal(str(best_ask_values[index])),
        "best_bid_size": Decimal(str(best_bid_size_values[index])),
        "best_ask_size": Decimal(str(best_ask_size_values[index])),
    }


def quote_supports_notional(quote: dict[str, Any], notional_usdt: Decimal) -> bool:
    if not isinstance(notional_usdt, Decimal) or not notional_usdt.is_finite() or notional_usdt <= 0:
        raise ValueError("notional_must_be_positive_decimal")
    bid, ask = quote["best_bid"], quote["best_ask"]
    bid_size, ask_size = quote["best_bid_size"], quote["best_ask_size"]
    if not all(x.is_finite() and x > 0 for x in (bid, ask, bid_size, ask_size)):
        return False
    if bid >= ask:
        return False
    # Require both sides to display the fixed notional so signal, random and
    # always-long controls use exactly the same eligible decision samples.
    return bid * bid_size >= notional_usdt and ask * ask_size >= notional_usdt


def executable_markout_bp(
    direction: int, entry: dict[str, Any], exit_quote: dict[str, Any]
) -> Decimal:
    """Gross top-of-book round-trip return, including the observed spread."""
    if isinstance(direction, bool) or direction not in (-1, 1):
        raise ValueError("direction_must_be_minus_one_or_plus_one")
    if direction == 1:
        return (exit_quote["best_bid"] / entry["best_ask"] - 1) * Decimal(10_000)
    return (entry["best_bid"] / exit_quote["best_ask"] - 1) * Decimal(10_000)


def deterministic_random_direction(date_utc: str, symbol: str, bucket_start_ms: int) -> int:
    key = f"eva-p2-random-control-v1|{date_utc}|{symbol}|{bucket_start_ms}".encode("ascii")
    return 1 if hashlib.sha256(key).digest()[0] & 1 else -1


def aggregate_minute_flows(path: Path, symbol: str) -> dict[int, Decimal]:
    """Aggregate signed quote notional in non-overlapping UTC-minute buckets."""
    flows: dict[int, Decimal] = {}
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"timestamp", "symbol", "side", "size", "price", "trdMatchID"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError("required_trade_columns_missing")
        for row in reader:
            if row.get("symbol") != symbol:
                continue
            match_id = row.get("trdMatchID")
            if not isinstance(match_id, str) or not match_id.strip():
                raise ValueError("invalid_trade_match_id_during_markout")
            timestamp = _decimal(row.get("timestamp"))
            price = _decimal(row.get("price"))
            size = _decimal(row.get("size"))
            side = row.get("side")
            if timestamp <= 0 or price <= 0 or size <= 0 or side not in ("Buy", "Sell"):
                raise ValueError("invalid_trade_row_during_markout")
            timestamp_ms = int(timestamp * Decimal(1000))
            bucket_start_ms = timestamp_ms // DECISION_INTERVAL_MS * DECISION_INTERVAL_MS
            signed = price * size * (Decimal(1) if side == "Buy" else Decimal(-1))
            flows[bucket_start_ms] = flows.get(bucket_start_ms, Decimal(0)) + signed
    return flows


def _stats(values: list[Decimal]) -> dict[str, Any]:
    if not values:
        return {
            "samples": 0, "gross_mean_bp": None, "gross_median_bp": None,
            "gross_positive_share": None, "net_after_fee_slippage_mean_bp": None,
            "net_positive_share": None,
        }
    mean = sum(values, Decimal(0)) / Decimal(len(values))
    median = Decimal(str(statistics.median(values)))
    net = mean - ROUND_TRIP_FEE_SLIPPAGE_BP
    return {
        "samples": len(values),
        "gross_mean_bp": round(float(mean), 6),
        "gross_median_bp": round(float(median), 6),
        "gross_positive_share": round(sum(v > 0 for v in values) / len(values), 6),
        "net_after_fee_slippage_mean_bp": round(float(net), 6),
        "net_positive_share": round(
            sum(v > ROUND_TRIP_FEE_SLIPPAGE_BP for v in values) / len(values), 6
        ),
    }


def compute_markouts(
    date_utc: str,
    symbol: str,
    flows: dict[int, Decimal],
    cts_values,
    best_bid_values,
    best_ask_values,
    best_bid_size_values,
    best_ask_size_values,
    latency_scenarios_ms: tuple[int, ...] = LATENCY_SCENARIOS_MS,
    max_quote_age_ms: int = DEFAULT_MAX_QUOTE_AGE_MS,
    notional_usdt: Decimal = DEFAULT_NOTIONAL_USDT,
) -> dict[str, Any]:
    validate_training_date(date_utc)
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
    day_start = int(dt.datetime.combine(
        dt.date.fromisoformat(date_utc), dt.time.min, tzinfo=dt.timezone.utc
    ).timestamp() * 1000)
    day_end = day_start + 86_400_000

    scenario_reports = {}
    for latency_ms in latency_scenarios_ms:
        samples = {
            horizon: {"signal": [], "random_direction": [], "always_long": [],
                      "entry_spread_bp": [], "exit_spread_bp": [],
                      "entry_quote_age_ms": [], "exit_quote_age_ms": [],
                      "exit_depth_sufficient": [], "exit_quote_rejected": 0,
                      "exit_target_outside_utc_day": 0}
            for horizon in HORIZONS_MS
        }
        nonzero_flow_minutes = 0
        eligible_minutes = 0
        depth_rejected_minutes = 0
        quote_rejected_minutes = 0
        entry_target_outside_utc_day = 0

        # Decisions occur only at minute boundaries. A 60-second interval makes
        # every tested horizon (<=30s) non-overlapping across successive decisions.
        for bucket_start in range(day_start, day_end, DECISION_INTERVAL_MS):
            flow = flows.get(bucket_start, Decimal(0))
            if flow == 0:
                continue
            nonzero_flow_minutes += 1
            decision_ms = bucket_start + DECISION_INTERVAL_MS
            entry_target_ms = decision_ms + latency_ms
            # Never use the archive's permitted post-midnight book overhang for
            # a prior-day entry, even when the quote-age gate would otherwise pass.
            if entry_target_ms >= day_end:
                entry_target_outside_utc_day += 1
                continue
            entry = select_quote(
                cts_values, best_bid_values, best_ask_values,
                best_bid_size_values, best_ask_size_values,
                entry_target_ms, max_quote_age_ms,
            )
            if entry is None:
                quote_rejected_minutes += 1
                continue
            if not quote_supports_notional(entry, notional_usdt):
                depth_rejected_minutes += 1
                continue
            eligible_minutes += 1
            signal_direction = 1 if flow > 0 else -1
            random_direction = deterministic_random_direction(date_utc, symbol, bucket_start)

            for horizon in HORIZONS_MS:
                group = samples[horizon]
                exit_target_ms = entry_target_ms + horizon
                if exit_target_ms >= day_end:
                    group["exit_target_outside_utc_day"] += 1
                    continue
                exit_quote = select_quote(
                    cts_values, best_bid_values, best_ask_values,
                    best_bid_size_values, best_ask_size_values,
                    exit_target_ms, max_quote_age_ms,
                )
                if exit_quote is None:
                    group["exit_quote_rejected"] += 1
                    continue
                group["signal"].append(executable_markout_bp(signal_direction, entry, exit_quote))
                group["random_direction"].append(executable_markout_bp(random_direction, entry, exit_quote))
                group["always_long"].append(executable_markout_bp(1, entry, exit_quote))
                entry_mid = (entry["best_bid"] + entry["best_ask"]) / 2
                exit_mid = (exit_quote["best_bid"] + exit_quote["best_ask"]) / 2
                group["entry_spread_bp"].append(
                    (entry["best_ask"] - entry["best_bid"]) / entry_mid * Decimal(10_000)
                )
                group["exit_spread_bp"].append(
                    (exit_quote["best_ask"] - exit_quote["best_bid"]) / exit_mid * Decimal(10_000)
                )
                group["entry_quote_age_ms"].append(Decimal(entry["age_ms"]))
                group["exit_quote_age_ms"].append(Decimal(exit_quote["age_ms"]))
                # Future exit depth is descriptive only and never filters a sample.
                group["exit_depth_sufficient"].append(
                    quote_supports_notional(exit_quote, notional_usdt)
                )

        horizon_report = {}
        for horizon, group in samples.items():
            horizon_report[f"{horizon}ms"] = {
                "signal": _stats(group["signal"]),
                "random_direction_control": _stats(group["random_direction"]),
                "always_long_control": _stats(group["always_long"]),
                "mean_entry_spread_bp": (
                    round(float(statistics.mean(group["entry_spread_bp"])), 6)
                    if group["entry_spread_bp"] else None
                ),
                "mean_exit_spread_bp": (
                    round(float(statistics.mean(group["exit_spread_bp"])), 6)
                    if group["exit_spread_bp"] else None
                ),
                "p95_entry_quote_age_ms": (
                    int(statistics.quantiles(group["entry_quote_age_ms"], n=20)[18])
                    if len(group["entry_quote_age_ms"]) >= 2 else (
                        int(group["entry_quote_age_ms"][0]) if group["entry_quote_age_ms"] else None
                    )
                ),
                "p95_exit_quote_age_ms": (
                    int(statistics.quantiles(group["exit_quote_age_ms"], n=20)[18])
                    if len(group["exit_quote_age_ms"]) >= 2 else (
                        int(group["exit_quote_age_ms"][0]) if group["exit_quote_age_ms"] else None
                    )
                ),
                "exit_quote_rejected_for_staleness_or_absence": group["exit_quote_rejected"],
                "exit_target_outside_utc_day": group["exit_target_outside_utc_day"],
                "exit_top_level_depth_sufficient_share": (
                    round(sum(group["exit_depth_sufficient"]) / len(group["exit_depth_sufficient"]), 6)
                    if group["exit_depth_sufficient"] else None
                ),
            }
        scenario_reports[f"{latency_ms}ms"] = {
            "counts": {
                "nonzero_flow_minutes": nonzero_flow_minutes,
                "entry_quote_and_depth_eligible_minutes": eligible_minutes,
                "entry_quote_rejected_minutes": quote_rejected_minutes,
                "entry_depth_rejected_minutes": depth_rejected_minutes,
                "entry_target_outside_utc_day": entry_target_outside_utc_day,
            },
            "horizons": horizon_report,
        }

    return {
        "method": {
            "decision_interval_ms": DECISION_INTERVAL_MS,
            "latency_stress_scenarios_ms": list(latency_scenarios_ms),
            "max_quote_age_ms": max_quote_age_ms,
            "fixed_top_of_book_notional_usdt": str(notional_usdt),
            "fee_plus_assumed_slippage_round_trip_bp": str(ROUND_TRIP_FEE_SLIPPAGE_BP),
            "quote_clock": "Bybit matching-engine cts; latest validated state at or before target",
            "entry_exit": "long enters ask/exits bid; short enters bid/exits ask; observed spread is already embedded in both quotes",
            "signal": "sign of exact-Decimal net signed quote notional in prior UTC minute; no threshold",
            "controls": "deterministic SHA-256 random direction and always-long on identical eligible samples",
            "sample_overlap": "one decision per UTC minute; maximum horizon 30 seconds; no overlapping decision windows",
            "depth_gate": "both top bid and ask must each display at least the fixed notional at entry; exit depth is reported but never used to filter future samples",
            "quote_numeric_representation": "book states come from the existing float-based replay guard; Decimal calculations use shortest round-trip string values, so this remains a diagnostic rather than exact-decimal accounting",
            "cost_interpretation": "24 bp is the conservative round-trip fee plus assumed slippage floor; observed bid/ask crossing already embeds the spread, so no separate spread deduction is added",
            "limitations": "exit depth sufficiency is a future diagnostic, not a sample filter; top-of-book displayed size is not a fill guarantee; no queue, market impact, or actual fill simulation",
        },
        "latency_scenarios": scenario_reports,
    }


def run_markout(
    date_utc: str, symbol: str, timeout: float = 60.0,
    max_quote_age_ms: int = DEFAULT_MAX_QUOTE_AGE_MS,
    notional_usdt: Decimal = DEFAULT_NOTIONAL_USDT,
) -> dict[str, Any]:
    validate_training_date(date_utc)
    if symbol not in SUPPORTED_SYMBOLS:
        raise ValueError("unsupported_bybit_linear_symbol")
    trade_url, book_url = archive_urls(date_utc, symbol)
    report: dict[str, Any] = {
        "schema_version": 1, "date_utc": date_utc, "symbol": symbol,
        "scope": "same-venue Bybit Linear trade + ob200 top-of-book executable-side markout diagnostic",
        "overall_status": "REVIEW_REQUIRED", "archives": {},
    }
    with tempfile.TemporaryDirectory(prefix=f"eva-bybit-markout-{symbol.lower()}-") as directory:
        root = Path(directory)
        trade_path, book_path = root / "trades.csv.gz", root / "orderbook.data.zip"
        report["archives"]["orderbook_download"] = download_archive(book_url, book_path, timeout)
        book = audit_orderbook_archive(book_path, symbol, collect_quotes=True)
        ts_values = book.pop("_clock_ts_values")
        cts_values = book.pop("_clock_cts_values")
        best_bid = book.pop("_best_bid_values")
        best_ask = book.pop("_best_ask_values")
        best_bid_size = book.pop("_best_bid_size_values")
        best_ask_size = book.pop("_best_ask_size_values")
        report["archives"]["trades_download"] = download_archive(trade_url, trade_path, timeout)
        trades = audit_trade_archive(trade_path, symbol, ts_values, cts_values)
        coverage = audit_day_coverage(date_utc, trades, book)

        alignment = trades.get("clock_alignment", {})
        alignment_ok = (
            trades.get("clock_alignment_valid") is True
            and alignment.get("ts", {}).get("matched_trades", 0) > 0
            and alignment.get("cts", {}).get("matched_trades", 0) > 0
        )
        trade_ok = (
            trades.get("schema_ok") is True and trades.get("gzip_crc_checked") is True
            and trades.get("row_count", 0) > 0 and trades.get("invalid_rows", 0) == 0
            and trades.get("symbol_mismatches", 0) == 0
            and trades.get("timestamp_regressions", 0) == 0
            and alignment_ok
            and coverage.get("trade_timestamps_within_utc_day") is True
        )
        cts_monotonic = all(
            cts_values[index] >= cts_values[index - 1]
            for index in range(1, len(cts_values))
        )
        ts_monotonic = all(
            ts_values[index] >= ts_values[index - 1]
            for index in range(1, len(ts_values))
        )
        quote_arrays_aligned = (
            len(ts_values) == len(cts_values) == len(best_bid) == len(best_ask)
            == len(best_bid_size) == len(best_ask_size)
        )
        book_ok = (
            book.get("schema_observed") is True and book.get("zip_crc_checked") is True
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
            and cts_monotonic and ts_monotonic and quote_arrays_aligned
        )
        report["archives"]["trade_audit"] = trades
        report["archives"]["orderbook_audit"] = book
        report["day_coverage"] = coverage
        report["global_book_clock_checks"] = {
            "ts_monotonic_across_all_zip_members": ts_monotonic,
            "cts_monotonic_across_all_zip_members": cts_monotonic,
            "quote_arrays_aligned_with_book_events": quote_arrays_aligned,
            "validated_quote_states": len(best_bid),
        }
        report["trade_stream_basic_checks_passed"] = trade_ok
        report["orderbook_stream_basic_checks_passed"] = book_ok
        if not (trade_ok and book_ok):
            return report
        flows = aggregate_minute_flows(trade_path, symbol)
        report["markout_diagnostic"] = compute_markouts(
            date_utc, symbol, flows, cts_values, best_bid, best_ask,
            best_bid_size, best_ask_size, LATENCY_SCENARIOS_MS,
            max_quote_age_ms, notional_usdt,
        )
        if all(
            report["markout_diagnostic"]["latency_scenarios"][f"{latency}ms"]["horizons"][f"{horizon}ms"]["signal"]["samples"] > 0
            for latency in LATENCY_SCENARIOS_MS for horizon in HORIZONS_MS
        ):
            report["overall_status"] = "TRADE_BOOK_MARKOUT_DIAGNOSTIC_OK"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True, choices=sorted(TRAINING_DATES))
    parser.add_argument("--symbol", required=True, choices=sorted(SUPPORTED_SYMBOLS))
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--max-quote-age-ms", type=int, default=DEFAULT_MAX_QUOTE_AGE_MS)
    parser.add_argument("--notional-usdt", default=str(DEFAULT_NOTIONAL_USDT))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.timeout > 180:
        parser.error("--timeout must be >0 and <=180 seconds")
    try:
        notional = Decimal(args.notional_usdt)
        if not notional.is_finite() or notional <= 0:
            raise ValueError
        report = run_markout(
            args.date, args.symbol, args.timeout,
            args.max_quote_age_ms, notional,
        )
    except (ValueError, InvalidOperation) as exc:
        parser.error(str(exc))
    report["checked_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(rendered)
    print(rendered, end="")
    return 0 if report["overall_status"] == "TRADE_BOOK_MARKOUT_DIAGNOSTIC_OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
