"""Preregistered Decimal microprice/depth markout diagnostic for Bybit Linear.

Historical/PAPER-only. Uses the fixed 2026-12-26..29 training archives,
identity-bound 200-level Decimal replay, and the cycle-251 sampling contract.
No strategy, fill, or PnL simulation; no holdout access.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import hashlib
import tempfile
import urllib.request
import zipfile
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any, Iterable

from bybit_linear_book_pressure_v1 import compute_book_pressure
from bybit_linear_executable_markout_v1 import deterministic_random_direction
from eva_bybit_decimal_standard_replay_v1 import DecimalBookReplayError, DecimalStandardBook
from project2_linear_decimal_replay_audit import (
    DuplicateJSONKeyError,
    ReplayAuditError,
    _iter_jsonl_lines,
    _unique_json_object,
)
from project2_linear_training_sequence_audit import (
    CHUNK_SIZE,
    MAX_ARCHIVE_BYTES,
    archive_specs,
)

TRAINING_DATES = frozenset({"2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29"})
SUPPORTED_SYMBOLS = frozenset({"BTCUSDT", "SOLUSDT"})
DECISION_INTERVAL_MS = 60_000
LATENCY_SCENARIOS_MS = (100, 250, 500)
HORIZONS_MS = (1_000, 5_000, 30_000)
MAX_QUOTE_AGE_MS = 250
MIN_TOP_NOTIONAL_USDT = Decimal("100")
ROUND_TRIP_FEE_SLIPPAGE_BP = Decimal("24")
LEVELS_USED = 5


def _reject_nonstandard_json_constant(value: str) -> None:
    raise ValueError("nonstandard_json_constant")


def validate_training_date(date_utc: str) -> dt.date:
    try:
        day = dt.date.fromisoformat(date_utc)
    except (TypeError, ValueError):
        raise ValueError("training_date_must_be_allowlisted_iso_utc_date") from None
    if day.isoformat() != date_utc or date_utc not in TRAINING_DATES:
        raise ValueError("training_date_must_be_allowlisted_iso_utc_date")
    return day


def _day_bounds(date_utc: str) -> tuple[int, int]:
    day = validate_training_date(date_utc)
    start = int(dt.datetime.combine(day, dt.time.min, tzinfo=dt.timezone.utc).timestamp() * 1000)
    return start, start + 86_400_000


def build_target_times(
    date_utc: str,
    latency_scenarios_ms: tuple[int, ...] = LATENCY_SCENARIOS_MS,
    horizons_ms: tuple[int, ...] = HORIZONS_MS,
) -> list[int]:
    """Build the exact preregistered decision, entry, and exit quote targets."""
    day_start, day_end = _day_bounds(date_utc)
    targets: set[int] = set()
    for decision_ms in range(day_start, day_end, DECISION_INTERVAL_MS):
        targets.add(decision_ms)
        for latency_ms in latency_scenarios_ms:
            entry_ms = decision_ms + latency_ms
            if entry_ms >= day_end:
                continue
            targets.add(entry_ms)
            for horizon_ms in horizons_ms:
                exit_ms = entry_ms + horizon_ms
                if exit_ms < day_end:
                    targets.add(exit_ms)
    return sorted(targets)


def _sample_state(state, target_ms: int) -> dict[str, Any] | None:
    if state is None or state.cts_ms > target_ms:
        return None
    result: dict[str, Any] = {
        "cts_ms": state.cts_ms,
        "best_bid": state.bids[0].price,
        "best_ask": state.asks[0].price,
        "best_bid_size": state.bids[0].size,
        "best_ask_size": state.asks[0].size,
        "microprice_displacement_bps": None,
        "depth_imbalance": None,
    }
    if len(state.bids) >= LEVELS_USED and len(state.asks) >= LEVELS_USED:
        features = compute_book_pressure(state)
        result["microprice_displacement_bps"] = features["microprice_displacement_bps"]
        result["depth_imbalance"] = features["depth_imbalance"]
    return result


def collect_target_samples(
    stream: Iterable[str],
    symbol: str,
    target_times: Iterable[int],
) -> dict[str, Any]:
    """Replay the complete JSONL stream and retain only last-before-target states."""
    if symbol not in SUPPORTED_SYMBOLS:
        raise ValueError("unsupported_bybit_linear_symbol")
    targets = sorted(set(target_times))
    if any(type(value) is not int or value < 0 for value in targets):
        raise ValueError("target_times_must_be_nonnegative_integers")

    book = DecimalStandardBook(expected_symbol=symbol, depth=200, max_levels=200)
    samples: dict[int, dict[str, Any] | None] = {}
    target_index = 0
    previous_state = None
    event_count = 0
    snapshot_count = 0
    delta_count = 0
    first_cts = None
    last_cts = None

    for line_number, raw in _iter_jsonl_lines(stream):
        if not raw.strip():
            continue
        try:
            event = json.loads(
                raw,
                object_pairs_hook=_unique_json_object,
                parse_constant=_reject_nonstandard_json_constant,
            )
        except DuplicateJSONKeyError:
            raise ReplayAuditError(f"duplicate_json_key_at_line:{line_number}") from None
        except (json.JSONDecodeError, ValueError, TypeError):
            raise ReplayAuditError(f"invalid_json_at_line:{line_number}") from None
        if not isinstance(event, dict):
            raise ReplayAuditError(f"non_object_event_at_line:{line_number}")
        try:
            state = book.apply(event)
        except DecimalBookReplayError as exc:
            raise ReplayAuditError(
                f"book_replay_rejected:{symbol}:line={line_number}:reason={str(exc)}"
            ) from None

        event_count += 1
        if event.get("type") == "snapshot":
            snapshot_count += 1
        elif event.get("type") == "delta":
            delta_count += 1
        first_cts = state.cts_ms if first_cts is None else first_cts
        last_cts = state.cts_ms

        # Do not finalize an equal-time target until all messages at that CTS
        # have been applied; the retained state is the last state at/before target.
        while target_index < len(targets) and targets[target_index] < state.cts_ms:
            target = targets[target_index]
            samples[target] = _sample_state(previous_state, target)
            target_index += 1
        previous_state = state

    while target_index < len(targets):
        target = targets[target_index]
        samples[target] = _sample_state(previous_state, target)
        target_index += 1

    if event_count == 0 or snapshot_count == 0:
        raise ReplayAuditError("archive_has_no_valid_snapshot")
    return {
        "samples": samples,
        "event_count": event_count,
        "snapshot_count": snapshot_count,
        "delta_count": delta_count,
        "first_cts_ms": first_cts,
        "last_cts_ms": last_cts,
    }


def _usable_quote(
    sample: dict[str, Any] | None,
    target_ms: int,
    *,
    require_depth: bool,
) -> dict[str, Any] | None:
    if sample is None:
        return None
    age_ms = target_ms - sample["cts_ms"]
    if age_ms < 0 or age_ms > MAX_QUOTE_AGE_MS:
        return None
    bid = sample["best_bid"]
    ask = sample["best_ask"]
    bid_size = sample["best_bid_size"]
    ask_size = sample["best_ask_size"]
    if not all(
        isinstance(value, Decimal) and value.is_finite() and value > 0
        for value in (bid, ask, bid_size, ask_size)
    ) or bid >= ask:
        return None
    if require_depth and (
        bid * bid_size < MIN_TOP_NOTIONAL_USDT
        or ask * ask_size < MIN_TOP_NOTIONAL_USDT
    ):
        return None
    return sample


def _direction(value: Decimal | None) -> int:
    if not isinstance(value, Decimal) or not value.is_finite():
        return 0
    return 1 if value > 0 else -1 if value < 0 else 0


def _random_direction(date_utc: str, symbol: str, decision_ms: int) -> int:
    return deterministic_random_direction(date_utc, symbol, decision_ms)


def _markout_bp(direction: int, entry: dict[str, Any], exit_quote: dict[str, Any]) -> Decimal:
    if direction == 1:
        return (exit_quote["best_bid"] / entry["best_ask"] - Decimal(1)) * Decimal(10_000)
    if direction == -1:
        return ((entry["best_bid"] - exit_quote["best_ask"]) / entry["best_bid"]) * Decimal(10_000)
    raise ValueError("direction_must_be_minus_one_or_plus_one")


def _decimal_stats(values: list[Decimal]) -> dict[str, Any]:
    if not values:
        return {
            "samples": 0,
            "gross_mean_bp": None,
            "gross_median_bp": None,
            "gross_positive_share": None,
            "net_after_fee_slippage_mean_bp": None,
            "net_positive_share": None,
        }
    with localcontext() as context:
        context.prec = 50
        ordered = sorted(values)
        count = Decimal(len(ordered))
        mean = sum(ordered, Decimal(0)) / count
        middle = len(ordered) // 2
        median = ordered[middle] if len(ordered) % 2 else (
            ordered[middle - 1] + ordered[middle]
        ) / Decimal(2)
        positive = sum(value > 0 for value in ordered)
        net_positive = sum(value > ROUND_TRIP_FEE_SLIPPAGE_BP for value in ordered)
        net_mean = mean - ROUND_TRIP_FEE_SLIPPAGE_BP
        return {
            "samples": len(ordered),
            "gross_mean_bp": str(mean),
            "gross_median_bp": str(median),
            "gross_positive_share": str(Decimal(positive) / count),
            "net_after_fee_slippage_mean_bp": str(net_mean),
            "net_positive_share": str(Decimal(net_positive) / count),
        }


def compute_book_pressure_markouts(
    date_utc: str,
    symbol: str,
    samples: dict[int, dict[str, Any] | None],
    decision_times: Iterable[int] | None = None,
    latency_scenarios_ms: tuple[int, ...] = LATENCY_SCENARIOS_MS,
    horizons_ms: tuple[int, ...] = HORIZONS_MS,
) -> dict[str, Any]:
    """Evaluate the two cycle-251 features separately on identical eligible samples."""
    day_start, day_end = _day_bounds(date_utc)
    if symbol not in SUPPORTED_SYMBOLS:
        raise ValueError("unsupported_bybit_linear_symbol")
    if not latency_scenarios_ms or any(type(x) is not int or x < 0 for x in latency_scenarios_ms):
        raise ValueError("invalid_latency_scenarios")
    if not horizons_ms or any(type(x) is not int or x <= 0 for x in horizons_ms):
        raise ValueError("invalid_horizons")
    decisions = (
        list(range(day_start, day_end, DECISION_INTERVAL_MS))
        if decision_times is None else list(decision_times)
    )
    if any(type(x) is not int or x < day_start or x >= day_end for x in decisions):
        raise ValueError("decision_times_outside_training_day")

    feature_keys = {
        "microprice_displacement": "microprice_displacement_bps",
        "five_level_depth_imbalance": "depth_imbalance",
    }
    reports: dict[str, Any] = {}
    for latency_ms in latency_scenarios_ms:
        reports[f"{latency_ms}ms"] = {}
        for feature_name, sample_key in feature_keys.items():
            counters = {
                "decision_quote_rejected": 0,
                "decision_depth_rejected": 0,
                "decision_feature_missing": 0,
                "decision_zero_signal": 0,
                "entry_quote_rejected": 0,
                "entry_depth_rejected": 0,
                "entry_target_outside_utc_day": 0,
            }
            groups = {
                horizon: {
                    "signal": [],
                    "random_direction": [],
                    "always_long": [],
                    "exit_quote_rejected": 0,
                    "exit_target_outside_utc_day": 0,
                }
                for horizon in horizons_ms
            }
            eligible_decisions = 0

            for decision_ms in decisions:
                decision_sample = samples.get(decision_ms)
                if decision_sample is None or _usable_quote(
                    decision_sample, decision_ms, require_depth=False
                ) is None:
                    counters["decision_quote_rejected"] += 1
                    continue
                if (
                    decision_sample["best_bid"] * decision_sample["best_bid_size"]
                    < MIN_TOP_NOTIONAL_USDT
                    or decision_sample["best_ask"] * decision_sample["best_ask_size"]
                    < MIN_TOP_NOTIONAL_USDT
                ):
                    counters["decision_depth_rejected"] += 1
                    continue
                feature_value = decision_sample.get(sample_key)
                if not isinstance(feature_value, Decimal) or not feature_value.is_finite():
                    counters["decision_feature_missing"] += 1
                    continue
                signal_direction = _direction(feature_value)
                if signal_direction == 0:
                    counters["decision_zero_signal"] += 1
                    continue

                entry_target_ms = decision_ms + latency_ms
                if entry_target_ms >= day_end:
                    counters["entry_target_outside_utc_day"] += 1
                    continue
                entry = _usable_quote(
                    samples.get(entry_target_ms), entry_target_ms, require_depth=True
                )
                if entry is None:
                    sample = samples.get(entry_target_ms)
                    if sample is None or _usable_quote(
                        sample, entry_target_ms, require_depth=False
                    ) is None:
                        counters["entry_quote_rejected"] += 1
                    else:
                        counters["entry_depth_rejected"] += 1
                    continue

                eligible_decisions += 1
                random_direction = _random_direction(date_utc, symbol, decision_ms)
                for horizon, group in groups.items():
                    exit_target_ms = entry_target_ms + horizon
                    if exit_target_ms >= day_end:
                        group["exit_target_outside_utc_day"] += 1
                        continue
                    exit_quote = _usable_quote(
                        samples.get(exit_target_ms), exit_target_ms, require_depth=False
                    )
                    if exit_quote is None:
                        group["exit_quote_rejected"] += 1
                        continue
                    group["signal"].append(_markout_bp(signal_direction, entry, exit_quote))
                    group["random_direction"].append(_markout_bp(random_direction, entry, exit_quote))
                    group["always_long"].append(_markout_bp(1, entry, exit_quote))

            reports[f"{latency_ms}ms"][feature_name] = {
                "counts": {**counters, "eligible_decisions": eligible_decisions},
                "horizons": {
                    f"{horizon}ms": {
                        "signal": _decimal_stats(group["signal"]),
                        "random_direction_control": _decimal_stats(group["random_direction"]),
                        "always_long_control": _decimal_stats(group["always_long"]),
                        "exit_quote_rejected_for_staleness_or_absence": group["exit_quote_rejected"],
                        "exit_target_outside_utc_day": group["exit_target_outside_utc_day"],
                    }
                    for horizon, group in groups.items()
                },
            }

    return {
        "method": {
            "decision_interval_ms": DECISION_INTERVAL_MS,
            "latency_scenarios_ms": list(latency_scenarios_ms),
            "horizons_ms": list(horizons_ms),
            "max_quote_age_ms": MAX_QUOTE_AGE_MS,
            "minimum_top_notional_usdt_each_side": str(MIN_TOP_NOTIONAL_USDT),
            "round_trip_fee_slippage_hurdle_bp": str(ROUND_TRIP_FEE_SLIPPAGE_BP),
            "book_clock": "Bybit matching-engine CTS; last fully replayed state at or before target",
            "entry_exit": "long enters ask/exits bid; short enters bid/exits ask; spread is embedded",
            "controls": "deterministic SHA-256 random direction and always-long on identical feature-eligible samples",
            "feature_arithmetic": "validated Decimal 200-level replay; exact Decimal microprice displacement and five-level depth imbalance",
            "scope": "training-only falsification diagnostic; no strategy, queue, fill, or PnL simulation",
        },
        "latency_scenarios": reports,
    }


def inspect_archive(
    spec: dict[str, Any],
    target_times: Iterable[int],
    *,
    opener=urllib.request.urlopen,
) -> tuple[dict[str, Any], dict[int, dict[str, Any] | None]]:
    digest = hashlib.sha256()
    total = 0
    with tempfile.TemporaryDirectory(prefix="eva-p2-book-pressure-") as temp:
        path = Path(temp) / "archive.zip"
        request = urllib.request.Request(
            spec["url"],
            headers={"User-Agent": "EVA-Project2-Decimal-Book-Pressure/1"},
        )
        with opener(request, timeout=180) as response, path.open("wb") as target:
            status = response.status if hasattr(response, "status") else response.getcode()
            if status != 200:
                raise ReplayAuditError(f"unexpected_http_status:{status}")
            while True:
                chunk = response.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > min(spec["expected_size"], MAX_ARCHIVE_BYTES):
                    raise ReplayAuditError("archive_download_size_limit_exceeded")
                digest.update(chunk)
                target.write(chunk)

        actual_sha = digest.hexdigest()
        if total != spec["expected_size"] or actual_sha != spec["expected_sha256"]:
            raise ReplayAuditError("archive_bytes_do_not_match_cycle255_verified_object")

        with zipfile.ZipFile(path, "r") as archive:
            members = [item for item in archive.infolist() if not item.is_dir()]
            if len(members) != 1:
                raise ReplayAuditError(f"unexpected_member_count:{len(members)}")
            with archive.open(members[0], "r") as raw:
                with io.TextIOWrapper(raw, encoding="utf-8") as text_stream:
                    replay = collect_target_samples(text_stream, spec["symbol"], target_times)

        report = {
            "date_utc": spec["date"],
            "symbol": spec["symbol"],
            "archive_bytes": total,
            "archive_sha256": actual_sha,
            "zip_crc_checked": True,
            "member_count": len(members),
            "member_name": members[0].filename,
            "replay_event_count": replay["event_count"],
            "snapshot_count": replay["snapshot_count"],
            "delta_count": replay["delta_count"],
            "first_cts_ms": replay["first_cts_ms"],
            "last_cts_ms": replay["last_cts_ms"],
            "target_count": len(replay["samples"]),
            "target_samples_available": sum(value is not None for value in replay["samples"].values()),
            "target_samples_with_five_levels": sum(
                value is not None and value["microprice_displacement_bps"] is not None
                and value["depth_imbalance"] is not None
                for value in replay["samples"].values()
            ),
        }
        return report, replay["samples"]


def run_all() -> dict[str, Any]:
    reports = []
    for spec in archive_specs():
        targets = build_target_times(spec["date"])
        archive_report, samples = inspect_archive(spec, targets)
        diagnostic = compute_book_pressure_markouts(spec["date"], spec["symbol"], samples)
        reports.append({**archive_report, "diagnostic": diagnostic})
    return {
        "schema_version": 1,
        "status": "TRAINING_BOOK_PRESSURE_MARKOUTS_COMPLETED",
        "scope": "Bybit Linear BTCUSDT/SOLUSDT, 2026-12-26..29 only",
        "archives_processed": len(reports),
        "interpretation": "Descriptive training falsification only. No strategy promotion or profitability claim.",
        "archives": reports,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run_all()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "archives_processed": report["archives_processed"],
        "output": str(args.output),
    }, sort_keys=True))
    return 0 if report["archives_processed"] == 8 else 2


if __name__ == "__main__":
    raise SystemExit(main())
