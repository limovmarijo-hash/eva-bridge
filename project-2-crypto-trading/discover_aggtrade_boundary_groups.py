"""Discover and audit every plausible 100 ms aggTrade group crossing a UTC minute.

Historical Binance USD-M data-quality research only. No trading signals.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

from audit_aggtrade_boundary_minute_attribution import audit_attribution, _zero_totals
from diagnose_aggtrade_rawtrade_crosswalk import (
    _agg_trade_rows, _multiply_exact, _raw_trade_rows,
)
from reconcile_raw_trades_daily_kline import _add_exact
from reconcile_aggtrades_1m_kline import METRICS, minute_open_ms, read_1m_klines, utc_day_bounds


def candidate_boundary_ms(timestamp_ms: int, day_end_ms: int) -> int | None:
    """Return the next minute boundary only when the aggregate starts <=100 ms before it."""
    boundary_ms = minute_open_ms(timestamp_ms) + 60_000
    distance_ms = boundary_ms - timestamp_ms
    if boundary_ms >= day_end_ms or not 0 < distance_ms <= 100:
        return None
    return boundary_ms


def discover_boundary_attributions(
    raw_rows,
    aggregate_rows,
    kline_totals: dict[int, dict[str, Decimal]],
    *,
    day_start_ms: int,
    day_end_ms: int,
) -> dict:
    """Discover candidate aggregates and compare their combined transfer per boundary."""
    candidates = []
    aggregate_minute_totals: dict[int, dict[str, Decimal]] = {}

    for record in aggregate_rows:
        timestamp_ms = record.timestamp_us // 1000
        if not day_start_ms <= timestamp_ms < day_end_ms:
            raise ValueError("aggregate timestamp falls outside the requested UTC day")
        minute_ms = minute_open_ms(timestamp_ms)
        totals = aggregate_minute_totals.setdefault(minute_ms, _zero_totals())
        quote = _multiply_exact(record.price, record.quantity)
        totals["base_volume"] = _add_exact(totals["base_volume"], record.quantity)
        totals["quote_volume"] = _add_exact(totals["quote_volume"], quote)
        if not record.buyer_maker:
            totals["taker_buy_base"] = _add_exact(totals["taker_buy_base"], record.quantity)
            totals["taker_buy_quote"] = _add_exact(totals["taker_buy_quote"], quote)

        boundary_ms = candidate_boundary_ms(timestamp_ms, day_end_ms)
        if boundary_ms is not None:
            candidates.append({
                "aggregate": record,
                "boundary_ms": boundary_ms,
                "first_trade_id": record.first_trade_id,
                "last_trade_id": record.last_trade_id,
            })

    ordered = sorted(candidates, key=lambda item: item["first_trade_id"])
    for previous, current in zip(ordered, ordered[1:]):
        if current["first_trade_id"] <= previous["last_trade_id"]:
            raise ValueError("candidate aggregate raw-ID ranges overlap")

    selected_raw = [[] for _ in ordered]
    ranges = [
        (item["first_trade_id"], item["last_trade_id"], index)
        for index, item in enumerate(ordered)
    ]
    range_index = 0
    for row in raw_rows:
        trade_id = row["trade_id"]
        while range_index < len(ranges) and trade_id > ranges[range_index][1]:
            range_index += 1
        if range_index < len(ranges):
            first_id, last_id, candidate_index = ranges[range_index]
            if first_id <= trade_id <= last_id:
                selected_raw[candidate_index].append(row)

    groups = []
    verified_groups = []
    non_crossing = 0
    rejected = 0

    for item, rows in zip(ordered, selected_raw):
        first_id = item["first_trade_id"]
        last_id = item["last_trade_id"]
        expected_ids = list(range(first_id, last_id + 1))
        actual_ids = [row["trade_id"] for row in rows]
        boundary_ms = item["boundary_ms"]
        aggregate = item["aggregate"]

        if actual_ids != expected_ids:
            rejected += 1
            groups.append({
                "status": "BOUNDARY_GROUP_REJECTED",
                "reason": "raw constituent IDs are missing, duplicated, or outside the expected range",
                "aggregate_id": aggregate.agg_id,
                "first_trade_id": first_id,
                "last_trade_id": last_id,
                "boundary_timestamp_ms": boundary_ms,
                "observed_raw_count": len(rows),
                "expected_raw_count": len(expected_ids),
            })
            continue

        timestamps = [row["timestamp_ms"] for row in rows]
        if not timestamps[0] < boundary_ms <= timestamps[-1]:
            non_crossing += 1
            continue

        previous_minute = boundary_ms - 60_000
        next_minute = boundary_ms
        try:
            report = audit_attribution(
                rows,
                aggregate,
                boundary_ms=boundary_ms,
                expected_first_id=first_id,
                expected_last_id=last_id,
                aggregate_minute_totals={
                    previous_minute: aggregate_minute_totals.get(previous_minute, _zero_totals()),
                    next_minute: aggregate_minute_totals.get(next_minute, _zero_totals()),
                },
                kline_minute_totals={
                    previous_minute: kline_totals[previous_minute],
                    next_minute: kline_totals[next_minute],
                },
            )
        except (KeyError, ValueError) as exc:
            rejected += 1
            groups.append({
                "status": "BOUNDARY_GROUP_REJECTED",
                "reason": str(exc),
                "aggregate_id": aggregate.agg_id,
                "first_trade_id": first_id,
                "last_trade_id": last_id,
                "boundary_timestamp_ms": boundary_ms,
            })
            continue

        # The single-group comparison is not a verdict when several groups share
        # one boundary. Retain the verified raw split and compare their sum below.
        for key in (
            "aggregate_minute_totals",
            "kline_minute_totals",
            "predicted_kline_minus_aggtrade_delta",
            "observed_kline_minus_aggtrade_delta",
            "metric_matches",
            "interpretation",
        ):
            report.pop(key, None)
        report["status"] = "RAW_GROUP_VERIFIED"
        report["candidate_boundary_timestamp_ms"] = boundary_ms
        groups.append(report)
        verified_groups.append(report)

    by_boundary: dict[int, list[dict]] = {}
    for report in verified_groups:
        by_boundary.setdefault(report["candidate_boundary_timestamp_ms"], []).append(report)

    boundaries = []
    matched_boundaries = 0
    unexplained_boundaries = 0
    for boundary_ms, boundary_groups in sorted(by_boundary.items()):
        previous_minute = boundary_ms - 60_000
        next_minute = boundary_ms
        transferred_base = Decimal(0)
        transferred_quote = Decimal(0)
        transferred_taker_buy_base = Decimal(0)
        transferred_taker_buy_quote = Decimal(0)
        for report in boundary_groups:
            base = Decimal(report["raw_at_or_after_boundary"]["base_volume"])
            quote = Decimal(report["raw_at_or_after_boundary"]["quote_volume"])
            transferred_base = _add_exact(transferred_base, base)
            transferred_quote = _add_exact(transferred_quote, quote)
            if not report["buyer_maker"]:
                transferred_taker_buy_base = _add_exact(transferred_taker_buy_base, base)
                transferred_taker_buy_quote = _add_exact(transferred_taker_buy_quote, quote)

        predicted = {
            previous_minute: {
                "base_volume": -transferred_base,
                "quote_volume": -transferred_quote,
                "taker_buy_base": -transferred_taker_buy_base,
                "taker_buy_quote": -transferred_taker_buy_quote,
            },
            next_minute: {
                "base_volume": transferred_base,
                "quote_volume": transferred_quote,
                "taker_buy_base": transferred_taker_buy_base,
                "taker_buy_quote": transferred_taker_buy_quote,
            },
        }
        observed = {}
        matches = {}
        for minute in (previous_minute, next_minute):
            agg = aggregate_minute_totals.get(minute, _zero_totals())
            kline = kline_totals[minute]
            observed[minute] = {
                metric: kline[metric] - agg[metric] for metric in METRICS
            }
            matches[minute] = {
                metric: observed[minute][metric] == predicted[minute][metric]
                for metric in METRICS
            }

        all_match = all(value for values in matches.values() for value in values.values())
        if all_match:
            matched_boundaries += 1
        else:
            unexplained_boundaries += 1

        serialize = lambda values: {
            str(minute): {key: str(value) for key, value in metrics.items()}
            for minute, metrics in values.items()
        }
        boundaries.append({
            "status": "BOUNDARY_ATTRIBUTION_MATCHED" if all_match else "BOUNDARY_ATTRIBUTION_NOT_EXPLAINED",
            "boundary_timestamp_ms": boundary_ms,
            "group_count": len(boundary_groups),
            "aggregate_ids": [report["aggregate_id"] for report in boundary_groups],
            "raw_at_or_after_boundary": {
                "base_volume": str(transferred_base),
                "quote_volume": str(transferred_quote),
                "taker_buy_base": str(transferred_taker_buy_base),
                "taker_buy_quote": str(transferred_taker_buy_quote),
            },
            "predicted_kline_minus_aggtrade_delta": serialize(predicted),
            "observed_kline_minus_aggtrade_delta": serialize(observed),
            "metric_matches": {
                str(minute): values for minute, values in matches.items()
            },
        })

    # A minute may be affected by two distinct boundaries: one group moves
    # volume into it from the previous minute, while another moves volume out
    # into the next minute. Compare the net contribution from every verified
    # boundary before assigning a day-level attribution status.
    minute_predicted: dict[int, dict[str, Decimal]] = {}
    minute_observed: dict[int, dict[str, Decimal]] = {}
    for boundary in boundaries:
        for minute_text, values in boundary["predicted_kline_minus_aggtrade_delta"].items():
            minute = int(minute_text)
            totals = minute_predicted.setdefault(minute, _zero_totals())
            for metric in METRICS:
                totals[metric] = _add_exact(totals[metric], Decimal(values[metric]))
        for minute_text, values in boundary["observed_kline_minus_aggtrade_delta"].items():
            minute = int(minute_text)
            observed_values = {metric: Decimal(values[metric]) for metric in METRICS}
            previous = minute_observed.get(minute)
            if previous is not None and previous != observed_values:
                raise ValueError(
                    f"conflicting observed Kline-minus-aggTrades values for minute {minute}"
                )
            minute_observed[minute] = observed_values

    minute_attributions = []
    matched_minutes = 0
    unexplained_minutes = 0
    for minute in sorted(minute_observed):
        observed_values = minute_observed[minute]
        predicted_values = minute_predicted.get(minute, _zero_totals())
        matches = {
            metric: observed_values[metric] == predicted_values[metric]
            for metric in METRICS
        }
        all_match = all(matches.values())
        if all_match:
            matched_minutes += 1
        else:
            unexplained_minutes += 1
        minute_attributions.append({
            "status": "MINUTE_ATTRIBUTION_MATCHED" if all_match else "MINUTE_ATTRIBUTION_NOT_EXPLAINED",
            "minute_open_timestamp_ms": minute,
            "predicted_kline_minus_aggtrade_delta": {
                key: str(value) for key, value in predicted_values.items()
            },
            "observed_kline_minus_aggtrade_delta": {
                key: str(value) for key, value in observed_values.items()
            },
            "metric_matches": matches,
        })

    if rejected:
        status = "BOUNDARY_CANDIDATE_REVIEW_REQUIRED"
    elif unexplained_minutes:
        status = "BOUNDARY_MINUTE_ATTRIBUTION_REVIEW_REQUIRED"
    elif matched_minutes:
        status = "BOUNDARY_MINUTE_ATTRIBUTION_MATCHED"
    else:
        status = "NO_BOUNDARY_CROSSING_GROUPS_FOUND"

    return {
        "status": status,
        "candidate_aggtrade_count": len(ordered),
        "crossing_group_count": len(verified_groups) + rejected,
        "non_crossing_candidate_count": non_crossing,
        "verified_group_count": len(verified_groups),
        "rejected_group_count": rejected,
        "boundary_count": len(boundaries),
        "matched_boundary_count": matched_boundaries,
        "unexplained_boundary_count": unexplained_boundaries,
        "affected_minute_count": len(minute_attributions),
        "matched_minute_count": matched_minutes,
        "unexplained_minute_count": unexplained_minutes,
        "groups": groups,
        "boundaries": boundaries,
        "minute_attributions": minute_attributions,
        "interpretation_limit": (
            "Results apply only to discovered candidate groups in this one symbol and UTC day. "
            "Boundary-local comparisons are diagnostic; the day-level verdict sums all verified "
            "cross-boundary transfers affecting each minute, including both its incoming and "
            "outgoing boundary contributions. They do not establish a universal Binance "
            "timestamp-allocation rule."
        ),
    }

def audit_archives(
    raw_archive: Path,
    raw_sidecar: Path,
    agg_archive: Path,
    agg_sidecar: Path,
    kline_archive: Path,
    *,
    day: str,
    symbol: str,
) -> dict:
    day_start_ms, day_end_ms = utc_day_bounds(day)
    raw_iter, raw_sha = _raw_trade_rows(raw_archive, raw_sidecar, day, symbol)
    agg_iter, agg_sha = _agg_trade_rows(agg_archive, agg_sidecar, day, symbol)
    kline_totals, kline_meta = read_1m_klines(kline_archive, day)

    report = discover_boundary_attributions(
        raw_iter,
        agg_iter,
        kline_totals,
        day_start_ms=day_start_ms,
        day_end_ms=day_end_ms,
    )
    report.update({
        "date_utc": day,
        "symbol": symbol,
        "market": "Binance USD-M Futures",
        "raw_archive_sha256": raw_sha,
        "agg_archive_sha256": agg_sha,
        "kline_archive": kline_meta,
    })
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--raw-zip", required=True, type=Path)
    parser.add_argument("--raw-checksum", required=True, type=Path)
    parser.add_argument("--agg-zip", required=True, type=Path)
    parser.add_argument("--agg-checksum", required=True, type=Path)
    parser.add_argument("--kline-zip", required=True, type=Path)
    args = parser.parse_args()
    report = audit_archives(
        args.raw_zip,
        args.raw_checksum,
        args.agg_zip,
        args.agg_checksum,
        args.kline_zip,
        day=args.date,
        symbol=args.symbol,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
