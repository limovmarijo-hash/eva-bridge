"""Verify one aggTrade group spanning two UTC-day archives and adjacent 1m Klines."""
from __future__ import annotations

import argparse
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

from audit_aggtrade_boundary_minute_attribution import (
    _utc_epoch_ms, audit_attribution,
)
from diagnose_aggtrade_rawtrade_crosswalk import (
    _agg_trade_rows, _multiply_exact, _raw_trade_rows,
)
from reconcile_raw_trades_daily_kline import _add_exact
from reconcile_aggtrades_1m_kline import METRICS, minute_open_ms, read_1m_klines


def _zero_totals():
    return {key: Decimal(0) for key in METRICS}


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
    report = audit_attribution(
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
