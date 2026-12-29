"""Focused raw-constituent audit for one USD-M aggTrade crossing a UTC minute boundary.

The command verifies both public archive checksums/ZIP CRCs before parsing and
uses the existing strict archive row readers. It is a historical data-quality
probe, not a trading signal or completeness claim beyond the selected group.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

from diagnose_aggtrade_rawtrade_crosswalk import _agg_trade_rows, _raw_trade_rows
from reconcile_raw_trades_daily_kline import _add_exact
from diagnose_aggtrade_rawtrade_crosswalk import _multiply_exact


def _utc_epoch_ms(value: str) -> int:
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
        raise ValueError("boundary must be an explicit UTC timestamp")
    epoch = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
    delta = parsed - epoch
    return (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000


def audit_group(
    raw_rows: list[dict],
    aggregate,
    *,
    boundary_ms: int,
    expected_first_id: int,
    expected_last_id: int,
) -> dict:
    if aggregate is None:
        raise ValueError("target aggregate is missing")
    if aggregate.first_trade_id != expected_first_id or aggregate.last_trade_id != expected_last_id:
        raise ValueError("aggregate raw-ID range differs from the expected range")
    if expected_first_id > expected_last_id:
        raise ValueError("expected raw-ID range is reversed")
    expected_count = expected_last_id - expected_first_id + 1
    ids = [row["trade_id"] for row in raw_rows]
    expected_ids = list(range(expected_first_id, expected_last_id + 1))
    if ids != expected_ids:
        raise ValueError("raw constituent IDs are missing, duplicated, or outside the expected range")
    if len(raw_rows) != expected_count:
        raise ValueError("raw constituent count differs from the inclusive ID range")

    if any(row["price"] != aggregate.price for row in raw_rows):
        raise ValueError("raw constituent price differs from aggregate price")
    if any(row["buyer_maker"] is not aggregate.buyer_maker for row in raw_rows):
        raise ValueError("raw constituent buyer-maker side differs from aggregate")
    raw_quantity = Decimal(0)
    raw_quote = Decimal(0)
    for row in raw_rows:
        raw_quantity = _add_exact(raw_quantity, row["quantity"])
        raw_quote = _add_exact(raw_quote, row["quote_quantity"])
    aggregate_quote = _multiply_exact(aggregate.price, aggregate.quantity)
    if raw_quantity != aggregate.quantity:
        raise ValueError("raw constituent quantity sum differs from aggregate quantity")
    if raw_quote != aggregate_quote:
        raise ValueError("raw constituent quote sum differs from aggregate price × quantity")

    times = [row["timestamp_ms"] for row in raw_rows]
    first_time, last_time = min(times), max(times)
    span = last_time - first_time
    if span > 100:
        raise ValueError("raw constituent group spans more than 100 ms")
    if not first_time < boundary_ms <= last_time:
        raise ValueError("raw constituent group does not cross the requested UTC minute boundary")
    aggregate_time_ms = aggregate.timestamp_us // 1000
    if aggregate_time_ms != first_time:
        raise ValueError("aggregate timestamp does not equal the first raw constituent timestamp")

    return {
        "status": "BOUNDARY_GROUP_VERIFIED",
        "aggregate_id": aggregate.agg_id,
        "first_trade_id": aggregate.first_trade_id,
        "last_trade_id": aggregate.last_trade_id,
        "raw_constituent_count": len(raw_rows),
        "price": str(aggregate.price),
        "quantity": str(aggregate.quantity),
        "quote_quantity": str(aggregate_quote),
        "buyer_maker": aggregate.buyer_maker,
        "aggregate_timestamp_ms": aggregate_time_ms,
        "first_raw_timestamp_ms": first_time,
        "last_raw_timestamp_ms": last_time,
        "group_span_ms": span,
        "boundary_timestamp_ms": boundary_ms,
        "raw_constituents_before_boundary": sum(t < boundary_ms for t in times),
        "raw_constituents_at_or_after_boundary": sum(t >= boundary_ms for t in times),
        "raw_quantity_sum": str(raw_quantity),
        "raw_quote_quantity_sum": str(raw_quote),
        "aggregate_timestamp_equals_first_raw_timestamp": True,
        "crosses_minute_boundary": True,
    }


def audit_archives(
    raw_archive: Path,
    raw_sidecar: Path,
    agg_archive: Path,
    agg_sidecar: Path,
    *,
    day: str,
    symbol: str,
    aggregate_id: int,
    expected_first_id: int,
    expected_last_id: int,
    boundary_utc: str,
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
    for record in agg_iter:
        if record.agg_id == aggregate_id:
            aggregate_count += 1
            selected_aggregate = record
    if aggregate_count != 1:
        raise ValueError(f"expected exactly one target aggregate row, found {aggregate_count}")

    report = audit_group(
        selected_raw,
        selected_aggregate,
        boundary_ms=boundary_ms,
        expected_first_id=expected_first_id,
        expected_last_id=expected_last_id,
    )
    report.update({
        "date_utc": day,
        "symbol": symbol,
        "market": "Binance USD-M Futures",
        "raw_archive_sha256": raw_sha,
        "agg_archive_sha256": agg_sha,
        "interpretation": (
            "The selected aggregate is exactly reconstructed from the listed raw "
            "constituents and crosses the requested minute boundary. This verifies "
            "only this group; it does not establish a universal allocation rule."
        ),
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
    parser.add_argument("--aggregate-id", required=True, type=int)
    parser.add_argument("--first-trade-id", required=True, type=int)
    parser.add_argument("--last-trade-id", required=True, type=int)
    parser.add_argument("--boundary-utc", required=True)
    args = parser.parse_args()
    report = audit_archives(
        Path(args.raw_zip), Path(args.raw_checksum),
        Path(args.agg_zip), Path(args.agg_checksum),
        day=args.date, symbol=args.symbol,
        aggregate_id=args.aggregate_id,
        expected_first_id=args.first_trade_id,
        expected_last_id=args.last_trade_id,
        boundary_utc=args.boundary_utc,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
