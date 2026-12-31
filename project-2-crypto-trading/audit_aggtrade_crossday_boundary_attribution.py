"""Verify one aggTrade group spanning two UTC-day archives and adjacent 1m Klines."""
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



def audit_crossday_group(
    raw_rows: list[dict], aggregate, *, boundary_ms: int,
    expected_first_id: int, expected_last_id: int,
    aggregate_minute_totals: dict[int, dict[str, Decimal]],
    kline_minute_totals: dict[int, dict[str, Decimal]],
) -> dict:
    """Compare raw timestamp allocation with the aggregate's actual timestamp bucket."""
    if aggregate is None:
        raise ValueError("target aggregate is missing")
    expected_ids = list(range(expected_first_id, expected_last_id + 1))
    ids = [row["trade_id"] for row in raw_rows]
    if ids != expected_ids:
        raise ValueError("raw constituent IDs are missing, duplicated, or outside the expected range")
    if not raw_rows:
        raise ValueError("raw constituent group is empty")
    times = [row["timestamp_ms"] for row in raw_rows]
    if any(right < left for left, right in zip(times, times[1:])):
        raise ValueError("raw constituent timestamps are not monotonic")
    if any(row["price"] != aggregate.price for row in raw_rows):
        raise ValueError("raw constituent price differs from aggregate price")
    if any(row["buyer_maker"] is not aggregate.buyer_maker for row in raw_rows):
        raise ValueError("raw constituent buyer-maker side differs from aggregate")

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

    aggregate_quote = _multiply_exact(aggregate.price, aggregate.quantity)
    if raw_quantity != aggregate.quantity:
        raise ValueError("raw constituent quantity sum differs from aggregate quantity")
    if raw_quote != aggregate_quote:
        raise ValueError("raw constituent quote sum differs from aggregate price × quantity")

    previous_minute = boundary_ms - 60_000
    next_minute = boundary_ms
    if any(minute not in aggregate_minute_totals for minute in (previous_minute, next_minute)):
        raise ValueError("aggregate minute totals are missing an adjacent boundary minute")
    if any(minute not in kline_minute_totals for minute in (previous_minute, next_minute)):
        raise ValueError("1m Kline totals are missing an adjacent boundary minute")

    aggregate_timestamp_ms = aggregate.timestamp_us // 1000
    aggregate_minute = minute_open_ms(aggregate_timestamp_ms)
    if aggregate_minute == previous_minute:
        predicted_base = {previous_minute: -after_quantity, next_minute: after_quantity}
        predicted_quote = {previous_minute: -after_quote, next_minute: after_quote}
        assignment = "previous_minute"
    elif aggregate_minute == next_minute:
        predicted_base = {previous_minute: before_quantity, next_minute: -before_quantity}
        predicted_quote = {previous_minute: before_quote, next_minute: -before_quote}
        assignment = "next_minute"
    else:
        predicted_base = {previous_minute: before_quantity, next_minute: after_quantity}
        predicted_quote = {previous_minute: before_quote, next_minute: after_quote}
        assignment = "outside_adjacent_minutes"

    predicted = {}
    observed = {}
    matches = {}
    for minute in (previous_minute, next_minute):
        predicted[minute] = {
            "base_volume": predicted_base[minute],
            "quote_volume": predicted_quote[minute],
            "taker_buy_base": predicted_base[minute] if not aggregate.buyer_maker else Decimal(0),
            "taker_buy_quote": predicted_quote[minute] if not aggregate.buyer_maker else Decimal(0),
        }
        observed[minute] = {
            metric: kline_minute_totals[minute][metric] - aggregate_minute_totals[minute][metric]
            for metric in METRICS
        }
        matches[minute] = {
            metric: observed[minute][metric] == predicted[minute][metric]
            for metric in METRICS
        }

    crosses_boundary = times[0] < boundary_ms <= times[-1]
    within_100ms = times[-1] - times[0] <= 100
    timestamp_within_group = times[0] <= aggregate_timestamp_ms <= times[-1]
    all_match = all(value for minute in matches.values() for value in minute.values())
    matched = crosses_boundary and within_100ms and timestamp_within_group and all_match

    def serialize(values):
        return {
            str(minute): {key: str(value) for key, value in metrics.items()}
            for minute, metrics in values.items()
        }

    return {
        "status": "BOUNDARY_ATTRIBUTION_MATCHED" if matched else "BOUNDARY_ATTRIBUTION_NOT_EXPLAINED",
        "aggregate_id": aggregate.agg_id,
        "first_trade_id": expected_first_id,
        "last_trade_id": expected_last_id,
        "raw_constituent_count": len(raw_rows),
        "price": str(aggregate.price),
        "quantity": str(aggregate.quantity),
        "quote_quantity": str(aggregate_quote),
        "buyer_maker": aggregate.buyer_maker,
        "aggregate_timestamp_ms": aggregate_timestamp_ms,
        "aggregate_timestamp_minute_ms": aggregate_minute,
        "aggregate_timestamp_matches_first_raw": aggregate_timestamp_ms == times[0],
        "aggregate_minute_assignment": assignment,
        "first_raw_timestamp_ms": times[0],
        "last_raw_timestamp_ms": times[-1],
        "group_span_ms": times[-1] - times[0],
        "group_within_100ms": within_100ms,
        "group_crosses_boundary": crosses_boundary,
        "aggregate_timestamp_within_raw_group": timestamp_within_group,
        "boundary_timestamp_ms": boundary_ms,
        "raw_constituents_before_boundary": before_count,
        "raw_constituents_at_or_after_boundary": after_count,
        "raw_quantity_sum": str(raw_quantity),
        "raw_quote_quantity_sum": str(raw_quote),
        "raw_before_boundary": {
            "count": before_count, "base_volume": str(before_quantity),
            "quote_volume": str(before_quote),
        },
        "raw_at_or_after_boundary": {
            "count": after_count, "base_volume": str(after_quantity),
            "quote_volume": str(after_quote),
        },
        "aggregate_minute_totals": serialize(aggregate_minute_totals),
        "kline_minute_totals": serialize(kline_minute_totals),
        "predicted_kline_minus_aggtrade_delta": serialize(predicted),
        "observed_kline_minus_aggtrade_delta": serialize(observed),
        "metric_matches": {str(minute): values for minute, values in matches.items()},
        "interpretation": (
            "The selected raw constituents reproduce the adjacent-minute Kline minus aggTrades "
            "deltas for this one group."
            if matched else
            "The selected group does not fully explain the observed adjacent-minute deltas; "
            "do not infer a timestamp-allocation rule from this sample."
        ),
    }

def audit_crossday_archives(
    *,
    raw_before_archive: Path, raw_before_sidecar: Path,
    raw_after_archive: Path, raw_after_sidecar: Path,
    agg_before_archive: Path, agg_before_sidecar: Path,
    agg_after_archive: Path, agg_after_sidecar: Path,
    kline_before_archive: Path, kline_after_archive: Path,
    day_before: str, day_after: str, symbol: str,
    aggregate_id: int, expected_first_id: int, expected_last_id: int,
    boundary_utc: str,
) -> dict:
    before_date = dt.date.fromisoformat(day_before)
    after_date = dt.date.fromisoformat(day_after)
    if after_date != before_date + dt.timedelta(days=1):
        raise ValueError("archive dates must be consecutive UTC days")
    boundary_ms = _utc_epoch_ms(boundary_utc)
    expected_boundary = int(
        dt.datetime.combine(after_date, dt.time(), tzinfo=dt.timezone.utc).timestamp() * 1000
    )
    if boundary_ms != expected_boundary:
        raise ValueError("boundary must be midnight UTC at the start of day_after")
    if expected_first_id > expected_last_id:
        raise ValueError("expected raw-ID range is reversed")

    raw_before, raw_before_sha = _raw_trade_rows(
        raw_before_archive, raw_before_sidecar, day_before, symbol
    )
    raw_after, raw_after_sha = _raw_trade_rows(
        raw_after_archive, raw_after_sidecar, day_after, symbol
    )
    selected_raw = []
    for iterator in (raw_before, raw_after):
        for row in iterator:
            if expected_first_id <= row["trade_id"] <= expected_last_id:
                selected_raw.append(row)
    selected_raw.sort(key=lambda row: row["trade_id"])

    previous_minute = boundary_ms - 60_000
    next_minute = boundary_ms
    aggregate_minute_totals = {
        previous_minute: _zero_totals(),
        next_minute: _zero_totals(),
    }
    selected_aggregate = None
    aggregate_count = 0
    agg_hashes = {}
    for day, archive, sidecar in (
        (day_before, agg_before_archive, agg_before_sidecar),
        (day_after, agg_after_archive, agg_after_sidecar),
    ):
        iterator, archive_sha = _agg_trade_rows(archive, sidecar, day, symbol)
        agg_hashes[day] = archive_sha
        for record in iterator:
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
            if record.agg_id == aggregate_id:
                aggregate_count += 1
                selected_aggregate = record
    if aggregate_count != 1:
        raise ValueError(f"expected exactly one target aggregate row, found {aggregate_count}")

    kline_before, kline_before_meta = read_1m_klines(kline_before_archive, day_before)
    kline_after, kline_after_meta = read_1m_klines(kline_after_archive, day_after)
    selected_kline = {
        previous_minute: kline_before[previous_minute],
        next_minute: kline_after[next_minute],
    }
    report = audit_crossday_group(
        selected_raw, selected_aggregate,
        boundary_ms=boundary_ms,
        expected_first_id=expected_first_id,
        expected_last_id=expected_last_id,
        aggregate_minute_totals=aggregate_minute_totals,
        kline_minute_totals=selected_kline,
    )
    report.update({
        "market": "Binance USD-M Futures",
        "symbol": symbol,
        "day_before_utc": day_before,
        "day_after_utc": day_after,
        "raw_archive_sha256": {
            day_before: raw_before_sha,
            day_after: raw_after_sha,
        },
        "agg_archive_sha256": agg_hashes,
        "kline_archive": {
            day_before: kline_before_meta,
            day_after: kline_after_meta,
        },
    })
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "raw-before-zip", "raw-before-checksum", "raw-after-zip", "raw-after-checksum",
        "agg-before-zip", "agg-before-checksum", "agg-after-zip", "agg-after-checksum",
        "kline-before-zip", "kline-after-zip",
    ):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--day-before", required=True)
    parser.add_argument("--day-after", required=True)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--aggregate-id", required=True, type=int)
    parser.add_argument("--first-trade-id", required=True, type=int)
    parser.add_argument("--last-trade-id", required=True, type=int)
    parser.add_argument("--boundary-utc", required=True)
    args = parser.parse_args()
    report = audit_crossday_archives(
        raw_before_archive=Path(args.raw_before_zip),
        raw_before_sidecar=Path(args.raw_before_checksum),
        raw_after_archive=Path(args.raw_after_zip),
        raw_after_sidecar=Path(args.raw_after_checksum),
        agg_before_archive=Path(args.agg_before_zip),
        agg_before_sidecar=Path(args.agg_before_checksum),
        agg_after_archive=Path(args.agg_after_zip),
        agg_after_sidecar=Path(args.agg_after_checksum),
        kline_before_archive=Path(args.kline_before_zip),
        kline_after_archive=Path(args.kline_after_zip),
        day_before=args.day_before, day_after=args.day_after, symbol=args.symbol,
        aggregate_id=args.aggregate_id,
        expected_first_id=args.first_trade_id,
        expected_last_id=args.last_trade_id,
        boundary_utc=args.boundary_utc,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
