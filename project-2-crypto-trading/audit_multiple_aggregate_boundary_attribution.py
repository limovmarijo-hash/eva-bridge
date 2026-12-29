"""Attribute all candidate aggTrade groups around one minute boundary.

Historical checksum-first data-quality audit. It makes no trading or strategy claims.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

from audit_aggtrade_boundary_minute_attribution import _utc_epoch_ms
from diagnose_aggtrade_rawtrade_crosswalk import (
    _agg_trade_rows, _multiply_exact, _raw_trade_rows,
)
from reconcile_raw_trades_daily_kline import _add_exact
from reconcile_aggtrades_1m_kline import METRICS, minute_open_ms, read_1m_klines


def _zero_totals():
    return {key: Decimal(0) for key in METRICS}


def _serialize(values):
    return {
        str(minute): {key: str(value) for key, value in metrics.items()}
        for minute, metrics in values.items()
    }


def audit_multiple_aggregate_boundary(
    *,
    raw_archive: Path, raw_sidecar: Path,
    agg_archive: Path, agg_sidecar: Path,
    kline_archive: Path,
    day: str, symbol: str, boundary_utc: str,
    window_ms: int = 100,
) -> dict:
    boundary_ms = _utc_epoch_ms(boundary_utc)
    if boundary_ms % 60_000:
        raise ValueError("boundary must be an exact UTC minute")
    boundary_day = dt.datetime.fromtimestamp(
        boundary_ms / 1000, tz=dt.timezone.utc
    ).date().isoformat()
    if boundary_day != day:
        raise ValueError("boundary UTC date must match archive date")
    if type(window_ms) is not int or not 1 <= window_ms <= 1_000:
        raise ValueError("window_ms must be between 1 and 1000")

    previous_minute = boundary_ms - 60_000
    next_minute = boundary_ms
    aggregate_minute_totals = {
        previous_minute: _zero_totals(),
        next_minute: _zero_totals(),
    }

    agg_iter, agg_sha = _agg_trade_rows(agg_archive, agg_sidecar, day, symbol)
    candidates = []
    for record in agg_iter:
        timestamp_ms = record.timestamp_us // 1000
        minute = minute_open_ms(timestamp_ms)
        if minute in aggregate_minute_totals:
            totals = aggregate_minute_totals[minute]
            quote = _multiply_exact(record.price, record.quantity)
            totals["base_volume"] = _add_exact(totals["base_volume"], record.quantity)
            totals["quote_volume"] = _add_exact(totals["quote_volume"], quote)
            if not record.buyer_maker:
                totals["taker_buy_base"] = _add_exact(
                    totals["taker_buy_base"], record.quantity
                )
                totals["taker_buy_quote"] = _add_exact(
                    totals["taker_buy_quote"], quote
                )
        if abs(timestamp_ms - boundary_ms) <= window_ms:
            candidates.append(record)

    candidates.sort(key=lambda row: row.first_trade_id)
    wanted_ids = set()
    for record in candidates:
        first_id, last_id = record.first_trade_id, record.last_trade_id
        if first_id > last_id or last_id - first_id + 1 > 10_000:
            raise ValueError("candidate aggregate has an invalid or oversized raw-ID range")
        group_ids = set(range(first_id, last_id + 1))
        if wanted_ids.intersection(group_ids):
            raise ValueError("candidate aggregate raw-ID ranges overlap")
        wanted_ids.update(group_ids)

    raw_iter, raw_sha = _raw_trade_rows(raw_archive, raw_sidecar, day, symbol)
    raw_by_id = {}
    for row in raw_iter:
        if row["trade_id"] in wanted_ids:
            if row["trade_id"] in raw_by_id:
                raise ValueError("duplicate raw trade ID in candidate ranges")
            raw_by_id[row["trade_id"]] = row

    predicted_totals = {
        previous_minute: _zero_totals(),
        next_minute: _zero_totals(),
    }
    candidate_reports = []
    groups_crossing = 0
    all_crossing_groups_valid = True

    for record in candidates:
        first_id, last_id = record.first_trade_id, record.last_trade_id
        raw_rows = [raw_by_id.get(trade_id) for trade_id in range(first_id, last_id + 1)]
        if any(row is None for row in raw_rows):
            raise ValueError(f"raw constituent IDs missing for aggregate {record.agg_id}")
        times = [row["timestamp_ms"] for row in raw_rows]
        if any(right < left for left, right in zip(times, times[1:])):
            raise ValueError(f"raw timestamps are not monotonic for aggregate {record.agg_id}")
        if any(row["price"] != record.price for row in raw_rows):
            raise ValueError(f"raw price mismatch for aggregate {record.agg_id}")
        if any(row["buyer_maker"] is not record.buyer_maker for row in raw_rows):
            raise ValueError(f"raw side mismatch for aggregate {record.agg_id}")

        raw_quantity = Decimal(0)
        raw_quote = Decimal(0)
        before_quantity = Decimal(0)
        before_quote = Decimal(0)
        after_quantity = Decimal(0)
        after_quote = Decimal(0)
        before_count = 0
        after_count = 0
        for row in raw_rows:
            raw_quantity = _add_exact(raw_quantity, row["quantity"])
            raw_quote = _add_exact(raw_quote, row["quote_quantity"])
            if row["timestamp_ms"] < boundary_ms:
                before_count += 1
                before_quantity = _add_exact(before_quantity, row["quantity"])
                before_quote = _add_exact(before_quote, row["quote_quantity"])
            else:
                after_count += 1
                after_quantity = _add_exact(after_quantity, row["quantity"])
                after_quote = _add_exact(after_quote, row["quote_quantity"])

        aggregate_quote = _multiply_exact(record.price, record.quantity)
        if raw_quantity != record.quantity:
            raise ValueError(f"raw quantity mismatch for aggregate {record.agg_id}")
        if raw_quote != aggregate_quote:
            raise ValueError(f"raw quote mismatch for aggregate {record.agg_id}")

        aggregate_timestamp_ms = record.timestamp_us // 1000
        aggregate_minute = minute_open_ms(aggregate_timestamp_ms)
        crosses = times[0] < boundary_ms <= times[-1]
        within_100ms = times[-1] - times[0] <= 100
        timestamp_within_group = times[0] <= aggregate_timestamp_ms <= times[-1]
        group_predicted = {
            previous_minute: _zero_totals(),
            next_minute: _zero_totals(),
        }
        assignment = "not_crossing"
        if crosses:
            groups_crossing += 1
            if aggregate_minute == previous_minute:
                base = {previous_minute: -after_quantity, next_minute: after_quantity}
                quote = {previous_minute: -after_quote, next_minute: after_quote}
                assignment = "previous_minute"
            elif aggregate_minute == next_minute:
                base = {previous_minute: before_quantity, next_minute: -before_quantity}
                quote = {previous_minute: before_quote, next_minute: -before_quote}
                assignment = "next_minute"
            else:
                base = {previous_minute: before_quantity, next_minute: after_quantity}
                quote = {previous_minute: before_quote, next_minute: after_quote}
                assignment = "outside_adjacent_minutes"
            for minute in (previous_minute, next_minute):
                group_predicted[minute]["base_volume"] = base[minute]
                group_predicted[minute]["quote_volume"] = quote[minute]
                if not record.buyer_maker:
                    group_predicted[minute]["taker_buy_base"] = base[minute]
                    group_predicted[minute]["taker_buy_quote"] = quote[minute]
            if not within_100ms or not timestamp_within_group:
                all_crossing_groups_valid = False

        for minute in (previous_minute, next_minute):
            for metric in METRICS:
                predicted_totals[minute][metric] = _add_exact(
                    predicted_totals[minute][metric], group_predicted[minute][metric]
                )

        candidate_reports.append({
            "aggregate_id": record.agg_id,
            "first_trade_id": first_id,
            "last_trade_id": last_id,
            "raw_constituent_count": len(raw_rows),
            "price": str(record.price),
            "quantity": str(record.quantity),
            "quote_quantity": str(aggregate_quote),
            "buyer_maker": record.buyer_maker,
            "aggregate_timestamp_ms": aggregate_timestamp_ms,
            "aggregate_timestamp_minute_ms": aggregate_minute,
            "aggregate_timestamp_matches_first_raw": aggregate_timestamp_ms == times[0],
            "aggregate_timestamp_within_raw_group": timestamp_within_group,
            "aggregate_minute_assignment": assignment,
            "first_raw_timestamp_ms": times[0],
            "last_raw_timestamp_ms": times[-1],
            "group_span_ms": times[-1] - times[0],
            "group_within_100ms": within_100ms,
            "group_crosses_boundary": crosses,
            "raw_before_boundary": {
                "count": before_count, "base_volume": str(before_quantity),
                "quote_volume": str(before_quote),
            },
            "raw_at_or_after_boundary": {
                "count": after_count, "base_volume": str(after_quantity),
                "quote_volume": str(after_quote),
            },
            "predicted_kline_minus_aggtrade_delta": _serialize(group_predicted),
        })

    kline_totals, kline_meta = read_1m_klines(kline_archive, day)
    selected_kline = {
        previous_minute: kline_totals[previous_minute],
        next_minute: kline_totals[next_minute],
    }
    observed = {
        minute: {
            metric: selected_kline[minute][metric] - aggregate_minute_totals[minute][metric]
            for metric in METRICS
        }
        for minute in (previous_minute, next_minute)
    }
    matches = {
        minute: {
            metric: observed[minute][metric] == predicted_totals[minute][metric]
            for metric in METRICS
        }
        for minute in (previous_minute, next_minute)
    }
    all_match = all(value for minute in matches.values() for value in minute.values())
    matched = groups_crossing > 0 and all_crossing_groups_valid and all_match

    return {
        "status": "BOUNDARY_ATTRIBUTION_MATCHED" if matched else "BOUNDARY_ATTRIBUTION_NOT_EXPLAINED",
        "symbol": symbol,
        "market": "Binance USD-M Futures",
        "date_utc": day,
        "boundary_timestamp_ms": boundary_ms,
        "candidate_window_ms": window_ms,
        "candidate_aggregate_count": len(candidates),
        "cross_boundary_aggregate_count": groups_crossing,
        "candidate_aggregates": candidate_reports,
        "aggregate_minute_totals": _serialize(aggregate_minute_totals),
        "kline_minute_totals": _serialize(selected_kline),
        "predicted_kline_minus_aggtrade_delta": _serialize(predicted_totals),
        "observed_kline_minus_aggtrade_delta": _serialize(observed),
        "metric_matches": {str(minute): values for minute, values in matches.items()},
        "raw_archive_sha256": raw_sha,
        "agg_archive_sha256": agg_sha,
        "kline_archive": kline_meta,
        "interpretation": (
            "All verified cross-boundary aggregate groups in the selected window reproduce "
            "the adjacent-minute Kline minus aggTrades deltas for this one boundary."
            if matched else
            "The verified candidate groups do not fully explain the adjacent-minute deltas; "
            "do not infer a general timestamp-allocation rule."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--boundary-utc", required=True)
    parser.add_argument("--raw-zip", required=True)
    parser.add_argument("--raw-checksum", required=True)
    parser.add_argument("--agg-zip", required=True)
    parser.add_argument("--agg-checksum", required=True)
    parser.add_argument("--kline-zip", required=True)
    parser.add_argument("--window-ms", type=int, default=100)
    args = parser.parse_args()
    report = audit_multiple_aggregate_boundary(
        raw_archive=Path(args.raw_zip), raw_sidecar=Path(args.raw_checksum),
        agg_archive=Path(args.agg_zip), agg_sidecar=Path(args.agg_checksum),
        kline_archive=Path(args.kline_zip),
        day=args.date, symbol=args.symbol, boundary_utc=args.boundary_utc,
        window_ms=args.window_ms,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
