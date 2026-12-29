"""Attribute one verified aggTrade boundary group to adjacent 1m Kline buckets.

Historical data-quality audit only. It does not infer a universal Binance rule
or produce a trading signal.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

from diagnose_aggtrade_rawtrade_crosswalk import (
    _agg_trade_rows, _multiply_exact, _raw_trade_rows,
)
from reconcile_raw_trades_daily_kline import _add_exact
from reconcile_aggtrades_1m_kline import METRICS, minute_open_ms, read_1m_klines


def _utc_epoch_ms(value: str) -> int:
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
        raise ValueError("boundary must be an explicit UTC timestamp")
    epoch = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
    delta = parsed - epoch
    return (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000


def _zero_totals() -> dict[str, Decimal]:
    return {key: Decimal(0) for key in METRICS}


def audit_attribution(
    raw_rows: list[dict],
    aggregate,
    *,
    boundary_ms: int,
    expected_first_id: int,
    expected_last_id: int,
    aggregate_minute_totals: dict[int, dict[str, Decimal]],
    kline_minute_totals: dict[int, dict[str, Decimal]],
) -> dict:
    if aggregate is None:
        raise ValueError("target aggregate is missing")
    if expected_first_id > expected_last_id:
        raise ValueError("expected raw-ID range is reversed")
    if aggregate.first_trade_id != expected_first_id or aggregate.last_trade_id != expected_last_id:
        raise ValueError("aggregate raw-ID range differs from the expected range")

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
    if before_count == 0 or after_count == 0:
        raise ValueError("raw constituent group does not contain trades on both sides of the boundary")
    first_time, last_time = times[0], times[-1]
    if last_time - first_time > 100:
        raise ValueError("raw constituent group spans more than 100 ms")
    if not first_time < boundary_ms <= last_time:
        raise ValueError("raw constituent group does not cross the requested UTC minute boundary")

    aggregate_timestamp_ms = aggregate.timestamp_us // 1000
    if aggregate_timestamp_ms != first_time:
        raise ValueError("aggregate timestamp does not equal the first raw constituent timestamp")
    previous_minute = boundary_ms - 60_000
    next_minute = boundary_ms
    if minute_open_ms(aggregate_timestamp_ms) != previous_minute:
        raise ValueError("aggregate timestamp is not in the minute immediately before the boundary")
    if previous_minute not in aggregate_minute_totals or next_minute not in aggregate_minute_totals:
        raise ValueError("aggregate minute totals are missing an adjacent boundary minute")
    if previous_minute not in kline_minute_totals or next_minute not in kline_minute_totals:
        raise ValueError("1m Kline totals are missing an adjacent boundary minute")

    predicted = {
        previous_minute: {
            "base_volume": -after_quantity,
            "quote_volume": -after_quote,
            "taker_buy_base": Decimal(0) if aggregate.buyer_maker else -after_quantity,
            "taker_buy_quote": Decimal(0) if aggregate.buyer_maker else -after_quote,
        },
        next_minute: {
            "base_volume": after_quantity,
            "quote_volume": after_quote,
            "taker_buy_base": Decimal(0) if aggregate.buyer_maker else after_quantity,
            "taker_buy_quote": Decimal(0) if aggregate.buyer_maker else after_quote,
        },
    }
    observed = {}
    matches = {}
    for minute in (previous_minute, next_minute):
        observed[minute] = {
            metric: kline_minute_totals[minute][metric] - aggregate_minute_totals[minute][metric]
            for metric in METRICS
        }
        matches[minute] = {
            metric: observed[minute][metric] == predicted[minute][metric]
            for metric in METRICS
        }

    all_match = all(value for minute in matches.values() for value in minute.values())

    def serialize(values):
        return {
            str(minute): {key: str(value) for key, value in metrics.items()}
            for minute, metrics in values.items()
        }

    return {
        "status": "BOUNDARY_ATTRIBUTION_MATCHED" if all_match else "BOUNDARY_ATTRIBUTION_NOT_EXPLAINED",
        "aggregate_id": aggregate.agg_id,
        "first_trade_id": expected_first_id,
        "last_trade_id": expected_last_id,
        "raw_constituent_count": len(raw_rows),
        "price": str(aggregate.price),
        "quantity": str(aggregate.quantity),
        "quote_quantity": str(aggregate_quote),
        "buyer_maker": aggregate.buyer_maker,
        "aggregate_timestamp_ms": aggregate_timestamp_ms,
        "first_raw_timestamp_ms": first_time,
        "last_raw_timestamp_ms": last_time,
        "group_span_ms": last_time - first_time,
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
        "metric_matches": {
            str(minute): values for minute, values in matches.items()
        },
        "interpretation": (
            "The selected raw constituents reproduce the adjacent-minute Kline minus aggTrades "
            "deltas for this one group."
            if all_match else
            "The selected group does not fully explain the observed adjacent-minute deltas; "
            "do not infer a timestamp-allocation rule from this sample."
        ),
    }


def audit_archives(
    raw_archive: Path, raw_sidecar: Path,
    agg_archive: Path, agg_sidecar: Path,
    kline_archive: Path, *,
    day: str, symbol: str, aggregate_id: int,
    expected_first_id: int, expected_last_id: int, boundary_utc: str,
) -> dict:
    boundary_ms = _utc_epoch_ms(boundary_utc)
    raw_iter, raw_sha = _raw_trade_rows(raw_archive, raw_sidecar, day, symbol)
    agg_iter, agg_sha = _agg_trade_rows(agg_archive, agg_sidecar, day, symbol)

    selected_raw = []
    for row in raw_iter:
        if expected_first_id <= row["trade_id"] <= expected_last_id:
            selected_raw.append(row)

    selected_aggregate = None
    aggregate_count = 0
    previous_minute = boundary_ms - 60_000
    next_minute = boundary_ms
    aggregate_minute_totals = {
        previous_minute: _zero_totals(),
        next_minute: _zero_totals(),
    }
    for record in agg_iter:
        timestamp_ms = record.timestamp_us // 1000
        minute = minute_open_ms(timestamp_ms)
        if minute in aggregate_minute_totals:
            totals = aggregate_minute_totals[minute]
            quote = _multiply_exact(record.price, record.quantity)
            totals["base_volume"] = _add_exact(totals["base_volume"], record.quantity)
            totals["quote_volume"] = _add_exact(totals["quote_volume"], quote)
            if not record.buyer_maker:
                totals["taker_buy_base"] = _add_exact(totals["taker_buy_base"], record.quantity)
                totals["taker_buy_quote"] = _add_exact(totals["taker_buy_quote"], quote)
        if record.agg_id == aggregate_id:
            aggregate_count += 1
            selected_aggregate = record
    if aggregate_count != 1:
        raise ValueError(f"expected exactly one target aggregate row, found {aggregate_count}")

    kline_totals, kline_meta = read_1m_klines(kline_archive, day)
    selected_kline = {
        previous_minute: kline_totals[previous_minute],
        next_minute: kline_totals[next_minute],
    }
    report = audit_attribution(
        selected_raw, selected_aggregate,
        boundary_ms=boundary_ms,
        expected_first_id=expected_first_id,
        expected_last_id=expected_last_id,
        aggregate_minute_totals=aggregate_minute_totals,
        kline_minute_totals=selected_kline,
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--raw-zip", required=True)
    parser.add_argument("--raw-checksum", required=True)
    parser.add_argument("--agg-zip", required=True)
    parser.add_argument("--agg-checksum", required=True)
    parser.add_argument("--kline-zip", required=True)
    parser.add_argument("--aggregate-id", required=True, type=int)
    parser.add_argument("--first-trade-id", required=True, type=int)
    parser.add_argument("--last-trade-id", required=True, type=int)
    parser.add_argument("--boundary-utc", required=True)
    args = parser.parse_args()
    report = audit_archives(
        Path(args.raw_zip), Path(args.raw_checksum),
        Path(args.agg_zip), Path(args.agg_checksum),
        Path(args.kline_zip),
        day=args.date, symbol=args.symbol,
        aggregate_id=args.aggregate_id,
        expected_first_id=args.first_trade_id,
        expected_last_id=args.last_trade_id,
        boundary_utc=args.boundary_utc,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
