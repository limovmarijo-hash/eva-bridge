"""Diagnostic crosswalk of Binance USD-M aggTrades to underlying raw trades.

This is deliberately not a Kline reconciliation. USD-M aggTrades aggregate
market fills by price/taking side over a 100ms window; some raw trades may not
be represented in aggTrades. The report preserves uncovered rows and
non-exact ranges for review instead of assuming they are errors.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import zipfile
from decimal import Decimal, localcontext
from itertools import chain
from pathlib import Path

from eva_tick_causal_flow_v6 import parse_aggtrade_row
from reconcile_raw_trades_daily_kline import (
    ArchiveValidationError,
    RAW_HEADER,
    _add_exact,
    _archive_symbol,
    _decimal,
    verified_zip_member,
)

UNCOVERED_SAMPLE_LIMIT = 100

AGG_HEADER = [
    "agg_trade_id", "price", "quantity", "first_trade_id",
    "last_trade_id", "transact_time", "is_buyer_maker",
]


def _multiply_exact(left: Decimal, right: Decimal) -> Decimal:
    min_exponent = left.as_tuple().exponent + right.as_tuple().exponent
    max_adjusted = left.adjusted() + right.adjusted()
    precision = max(1, max_adjusted - min_exponent + 2)
    with localcontext() as context:
        context.prec = precision
        return left * right


def _raw_trade_rows(archive: Path, sidecar: Path, day: str, symbol: str):
    archive_symbol = _archive_symbol(archive, "trades", day, "RAW")
    if archive_symbol != symbol:
        raise ArchiveValidationError("RAW_ARCHIVE_SYMBOL_MISMATCH")
    member, archive_sha = verified_zip_member(archive, sidecar, "RAW")
    if member != f"{symbol}-trades-{day}.csv":
        raise ArchiveValidationError("RAW_ARCHIVE_MEMBER_IDENTITY_MISMATCH")

    def rows():
        with zipfile.ZipFile(archive) as zf:
            with zf.open(member) as raw:
                reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
                if next(reader, None) != RAW_HEADER:
                    raise ArchiveValidationError("RAW_HEADER_MISMATCH")
                previous_id = None
                previous_time = None
                count = 0
                for row_number, row in enumerate(reader, start=2):
                    if len(row) != 6:
                        raise ArchiveValidationError(f"RAW_COLUMN_COUNT:row={row_number}")
                    try:
                        trade_id = int(row[0])
                        timestamp_ms = int(row[4])
                    except (TypeError, ValueError) as exc:
                        raise ArchiveValidationError(f"RAW_INVALID_ID_OR_TIME:row={row_number}") from exc
                    if trade_id < 0:
                        raise ArchiveValidationError(f"RAW_INVALID_ID:row={row_number}")
                    if previous_id is not None and trade_id <= previous_id:
                        raise ArchiveValidationError(f"RAW_ID_NOT_STRICTLY_INCREASING:row={row_number}")
                    if previous_time is not None and timestamp_ms < previous_time:
                        raise ArchiveValidationError(f"RAW_TIME_NOT_MONOTONIC:row={row_number}")
                    price = _decimal(row[1], "PRICE", row_number)
                    quantity = _decimal(row[2], "QUANTITY", row_number)
                    quote_quantity = _decimal(row[3], "QUOTE_QUANTITY", row_number)
                    maker_text = row[5].strip().lower()
                    if maker_text not in ("true", "false"):
                        raise ArchiveValidationError(f"RAW_INVALID_MAKER_FLAG:row={row_number}")
                    maker = maker_text == "true"
                    previous_id = trade_id
                    previous_time = timestamp_ms
                    count += 1
                    yield {
                        "trade_id": trade_id,
                        "price": price,
                        "quantity": quantity,
                        "quote_quantity": quote_quantity,
                        "timestamp_ms": timestamp_ms,
                        "buyer_maker": maker,
                    }
                if count == 0:
                    raise ArchiveValidationError("RAW_ARCHIVE_HAS_NO_TRADES")

    return rows(), archive_sha


def _agg_trade_rows(archive: Path, sidecar: Path, day: str, symbol: str):
    archive_symbol = _archive_symbol(archive, "aggTrades", day, "AGG")
    if archive_symbol != symbol:
        raise ArchiveValidationError("AGG_ARCHIVE_SYMBOL_MISMATCH")
    member, archive_sha = verified_zip_member(archive, sidecar, "AGG")
    if member != f"{symbol}-aggTrades-{day}.csv":
        raise ArchiveValidationError("AGG_ARCHIVE_MEMBER_IDENTITY_MISMATCH")

    def rows():
        with zipfile.ZipFile(archive) as zf:
            with zf.open(member) as raw:
                reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
                first = next(reader, None)
                if first is None:
                    raise ArchiveValidationError("AGG_ARCHIVE_HAS_NO_ROWS")
                if first == AGG_HEADER:
                    data_rows = reader
                else:
                    data_rows = chain((first,), reader)
                previous_agg_id = None
                previous_first_id = None
                previous_timestamp_us = None
                count = 0
                for row_number, row in enumerate(data_rows, start=2 if first == AGG_HEADER else 1):
                    try:
                        record = parse_aggtrade_row(
                            row, market_type="um", timestamp_unit="ms"
                        )
                    except ValueError as exc:
                        raise ArchiveValidationError(f"AGG_ROW_INVALID:row={row_number}:{exc}") from exc
                    if previous_agg_id is not None and record.agg_id <= previous_agg_id:
                        raise ArchiveValidationError(f"AGG_ID_NOT_STRICTLY_INCREASING:row={row_number}")
                    if previous_first_id is not None and record.first_trade_id <= previous_first_id:
                        raise ArchiveValidationError(f"AGG_FIRST_TRADE_ID_NOT_INCREASING:row={row_number}")
                    if previous_timestamp_us is not None and record.timestamp_us < previous_timestamp_us:
                        raise ArchiveValidationError(f"AGG_TIMESTAMP_NOT_MONOTONIC:row={row_number}")
                    previous_agg_id = record.agg_id
                    previous_first_id = record.first_trade_id
                    previous_timestamp_us = record.timestamp_us
                    count += 1
                    yield record
                if count == 0:
                    raise ArchiveValidationError("AGG_ARCHIVE_HAS_NO_TRADES")

    return rows(), archive_sha


def diagnose_crosswalk(
    raw_archive: Path,
    raw_sidecar: Path,
    agg_archive: Path,
    agg_sidecar: Path,
    *,
    day: str,
    symbol: str,
) -> dict:
    dt.date.fromisoformat(day)
    raw_symbol = _archive_symbol(raw_archive, "trades", day, "RAW")
    agg_symbol = _archive_symbol(agg_archive, "aggTrades", day, "AGG")
    if raw_symbol != symbol or agg_symbol != symbol or raw_symbol != agg_symbol:
        raise ArchiveValidationError("ARCHIVE_SYMBOL_MISMATCH")

    raw_iter, raw_sha = _raw_trade_rows(raw_archive, raw_sidecar, day, symbol)
    agg_iter, agg_sha = _agg_trade_rows(agg_archive, agg_sidecar, day, symbol)
    current_raw = next(raw_iter, None)
    raw_min_id = current_raw["trade_id"] if current_raw is not None else None

    raw_trade_count = 0
    agg_trade_count = 0
    raw_uncovered_count = 0
    raw_uncovered_before_count = 0
    raw_uncovered_between_count = 0
    raw_uncovered_after_count = 0
    raw_uncovered_first_id = None
    raw_uncovered_last_id = None
    raw_uncovered_sample = []
    raw_uncovered_sample_truncated = False
    exact_range_count = 0
    filtered_quantity_match_count = 0
    quantity_mismatch_count = 0
    boundary_range_count = 0
    endpoint_mismatch_count = 0
    price_side_mismatch_count = 0
    raw_id_span_gap_estimate = 0
    internal_endpoint_mismatch_count = 0
    boundary_partial_range_count = 0
    aggregate_timestamp_equals_last_raw_time_count = 0
    aggregate_timestamp_delta_min_ms = None
    aggregate_timestamp_delta_max_ms = None
    group_span_over_100ms_count = 0
    max_group_span_ms = 0
    total_agg_quantity = Decimal(0)
    total_agg_quote_quantity = Decimal(0)
    total_raw_quantity_in_ranges = Decimal(0)
    total_matching_raw_quantity = Decimal(0)
    total_raw_quote_quantity_in_ranges = Decimal(0)
    total_matching_raw_quote_quantity = Decimal(0)
    quote_quantity_mismatch_count = 0

    def mark_uncovered(raw_row, bucket):
        nonlocal raw_uncovered_count, raw_uncovered_first_id, raw_uncovered_last_id
        nonlocal raw_uncovered_before_count, raw_uncovered_between_count, raw_uncovered_after_count
        nonlocal raw_uncovered_sample_truncated
        raw_uncovered_count += 1
        if len(raw_uncovered_sample) < UNCOVERED_SAMPLE_LIMIT:
            raw_uncovered_sample.append({
                "bucket": bucket,
                "trade_id": raw_row["trade_id"],
                "timestamp_ms": raw_row["timestamp_ms"],
                "price": str(raw_row["price"]),
                "quantity": str(raw_row["quantity"]),
                "quote_quantity": str(raw_row["quote_quantity"]),
                "buyer_maker": raw_row["buyer_maker"],
            })
        else:
            raw_uncovered_sample_truncated = True
        raw_uncovered_first_id = (
            raw_row["trade_id"] if raw_uncovered_first_id is None
            else min(raw_uncovered_first_id, raw_row["trade_id"])
        )
        raw_uncovered_last_id = raw_row["trade_id"]
        if bucket == "before":
            raw_uncovered_before_count += 1
        elif bucket == "between":
            raw_uncovered_between_count += 1
        else:
            raw_uncovered_after_count += 1

    previous_agg_last_id = None
    for aggregate in agg_iter:
        agg_trade_count += 1
        total_agg_quantity = _add_exact(total_agg_quantity, aggregate.quantity)
        aggregate_quote_quantity = _multiply_exact(aggregate.price, aggregate.quantity)
        total_agg_quote_quantity = _add_exact(total_agg_quote_quantity, aggregate_quote_quantity)

        while current_raw is not None and current_raw["trade_id"] < aggregate.first_trade_id:
            raw_trade_count += 1
            mark_uncovered(current_raw, "before" if previous_agg_last_id is None else "between")
            current_raw = next(raw_iter, None)

        range_rows = []
        while current_raw is not None and current_raw["trade_id"] <= aggregate.last_trade_id:
            raw_trade_count += 1
            range_rows.append(current_raw)
            current_raw = next(raw_iter, None)

        if (
            previous_agg_last_id is not None
            and aggregate.first_trade_id <= previous_agg_last_id
        ):
            endpoint_mismatch_count += 1
            internal_endpoint_mismatch_count += 1

        if not range_rows:
            # An empty range is a boundary observation only when it lies
            # wholly before the raw archive starts or after the raw archive
            # has ended. If later raw rows exist, the missing interval is
            # internal and must be surfaced for review.
            empty_range_at_boundary = (
                current_raw is None
                or (
                    raw_min_id is not None
                    and aggregate.last_trade_id < raw_min_id
                )
            )
            endpoint_mismatch_count += 1
            if empty_range_at_boundary:
                boundary_range_count += 1
            else:
                internal_endpoint_mismatch_count += 1
            previous_agg_last_id = aggregate.last_trade_id
            continue

        first_present = range_rows[0]["trade_id"] == aggregate.first_trade_id
        last_present = range_rows[-1]["trade_id"] == aggregate.last_trade_id
        start_boundary = (
            not first_present and raw_min_id is not None
            and aggregate.first_trade_id < raw_min_id
        )
        end_boundary = not last_present and current_raw is None
        is_boundary = start_boundary or end_boundary
        if not first_present or not last_present:
            endpoint_mismatch_count += 1
        if is_boundary:
            boundary_range_count += 1
        elif not first_present or not last_present:
            internal_endpoint_mismatch_count += 1

        expected_id_span = aggregate.last_trade_id - aggregate.first_trade_id + 1
        if len(range_rows) < expected_id_span:
            raw_id_span_gap_estimate += expected_id_span - len(range_rows)

        range_quantity = Decimal(0)
        matching_quantity = Decimal(0)
        range_quote_quantity = Decimal(0)
        matching_quote_quantity = Decimal(0)
        nonmatching = 0
        min_raw_time = None
        max_raw_time = None
        for raw_row in range_rows:
            range_quantity = _add_exact(range_quantity, raw_row["quantity"])
            range_quote_quantity = _add_exact(range_quote_quantity, raw_row["quote_quantity"])
            min_raw_time = (
                raw_row["timestamp_ms"] if min_raw_time is None
                else min(min_raw_time, raw_row["timestamp_ms"])
            )
            max_raw_time = (
                raw_row["timestamp_ms"] if max_raw_time is None
                else max(max_raw_time, raw_row["timestamp_ms"])
            )
            if (
                raw_row["price"] == aggregate.price
                and raw_row["buyer_maker"] == aggregate.buyer_maker
            ):
                matching_quantity = _add_exact(matching_quantity, raw_row["quantity"])
                matching_quote_quantity = _add_exact(
                    matching_quote_quantity, raw_row["quote_quantity"]
                )
            else:
                nonmatching += 1

        total_raw_quantity_in_ranges = _add_exact(total_raw_quantity_in_ranges, range_quantity)
        total_matching_raw_quantity = _add_exact(total_matching_raw_quantity, matching_quantity)
        total_raw_quote_quantity_in_ranges = _add_exact(
            total_raw_quote_quantity_in_ranges, range_quote_quantity
        )
        total_matching_raw_quote_quantity = _add_exact(
            total_matching_raw_quote_quantity, matching_quote_quantity
        )
        if nonmatching:
            price_side_mismatch_count += nonmatching

        qty_match_all = range_quantity == aggregate.quantity
        qty_match_matching = matching_quantity == aggregate.quantity
        quote_match_all = range_quote_quantity == aggregate_quote_quantity
        quote_match_matching = matching_quote_quantity == aggregate_quote_quantity
        no_id_gaps = len(range_rows) == expected_id_span
        if is_boundary:
            if not qty_match_all and not qty_match_matching:
                boundary_partial_range_count += 1
        else:
            if not quote_match_all and not quote_match_matching:
                quote_quantity_mismatch_count += 1
            if (
                qty_match_all and quote_match_all and nonmatching == 0
                and no_id_gaps and first_present and last_present
            ):
                exact_range_count += 1
            elif qty_match_matching and quote_match_matching and first_present and last_present:
                filtered_quantity_match_count += 1
            else:
                quantity_mismatch_count += 1

        if min_raw_time is not None and max_raw_time is not None:
            span_ms = max_raw_time - min_raw_time
            max_group_span_ms = max(max_group_span_ms, span_ms)
            if span_ms > 100:
                group_span_over_100ms_count += 1
            delta_ms = aggregate.timestamp_us // 1000 - max_raw_time
            aggregate_timestamp_delta_min_ms = (
                delta_ms if aggregate_timestamp_delta_min_ms is None
                else min(aggregate_timestamp_delta_min_ms, delta_ms)
            )
            aggregate_timestamp_delta_max_ms = (
                delta_ms if aggregate_timestamp_delta_max_ms is None
                else max(aggregate_timestamp_delta_max_ms, delta_ms)
            )
            if delta_ms == 0:
                aggregate_timestamp_equals_last_raw_time_count += 1

        previous_agg_last_id = aggregate.last_trade_id

    while current_raw is not None:
        raw_trade_count += 1
        mark_uncovered(current_raw, "after")
        current_raw = next(raw_iter, None)

    review_required = bool(
        quantity_mismatch_count
        or quote_quantity_mismatch_count
        or internal_endpoint_mismatch_count
    )
    return {
        "date_utc": day,
        "symbol": symbol,
        "market": "Binance USD-M Futures",
        "status": "DIAGNOSTIC_COMPLETE",
        "review_required": review_required,
        "raw_sha256": raw_sha,
        "agg_sha256": agg_sha,
        "raw_trade_count": raw_trade_count,
        "agg_trade_count": agg_trade_count,
        "raw_uncovered_count": raw_uncovered_count,
        # This describes ID-range coverage only; it does not classify why a
        # raw trade lies outside aggTrade ranges or imply data corruption.
        "raw_trade_id_range_coverage_complete": raw_uncovered_count == 0,
        "raw_uncovered_before_count": raw_uncovered_before_count,
        "raw_uncovered_between_count": raw_uncovered_between_count,
        "raw_uncovered_after_count": raw_uncovered_after_count,
        "raw_uncovered_first_id": raw_uncovered_first_id,
        "raw_uncovered_last_id": raw_uncovered_last_id,
        "raw_uncovered_sample": raw_uncovered_sample,
        "raw_uncovered_sample_limit": UNCOVERED_SAMPLE_LIMIT,
        "raw_uncovered_sample_truncated": raw_uncovered_sample_truncated,
        "exact_range_match_count": exact_range_count,
        "filtered_quantity_match_count": filtered_quantity_match_count,
        "quantity_mismatch_count": quantity_mismatch_count,
        "quote_quantity_mismatch_count": quote_quantity_mismatch_count,
        "boundary_range_count": boundary_range_count,
        "boundary_partial_range_count": boundary_partial_range_count,
        "endpoint_mismatch_count": endpoint_mismatch_count,
        "internal_endpoint_mismatch_count": internal_endpoint_mismatch_count,
        "price_side_mismatch_raw_count": price_side_mismatch_count,
        "raw_id_span_gap_estimate": raw_id_span_gap_estimate,
        "aggregate_timestamp_equals_last_raw_time_count": aggregate_timestamp_equals_last_raw_time_count,
        "aggregate_timestamp_delta_min_ms": aggregate_timestamp_delta_min_ms,
        "aggregate_timestamp_delta_max_ms": aggregate_timestamp_delta_max_ms,
        "group_span_over_100ms_count": group_span_over_100ms_count,
        "max_group_span_ms": max_group_span_ms,
        "total_agg_quantity": str(total_agg_quantity),
        "total_agg_quote_quantity": str(total_agg_quote_quantity),
        "total_raw_quantity_inside_agg_ranges": str(total_raw_quantity_in_ranges),
        "total_matching_raw_quantity_inside_agg_ranges": str(total_matching_raw_quantity),
        "total_raw_quote_quantity_inside_agg_ranges": str(total_raw_quote_quantity_in_ranges),
        "total_matching_raw_quote_quantity_inside_agg_ranges": str(total_matching_raw_quote_quantity),
        "interpretation": (
            "Uncovered raw trades and non-exact ranges are diagnostic observations, not automatically errors. "
            "USD-M aggTrades aggregate market fills by price and taking side over 100ms; insurance-fund and ADL trades are not aggregated. "
            "RPI orders are included in aggregate quantity q without a separate archive tag. "
            "Do not infer exact Kline equivalence or execution completeness from this crosswalk."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--raw-zip", required=True)
    parser.add_argument("--raw-checksum", required=True)
    parser.add_argument("--agg-zip", required=True)
    parser.add_argument("--agg-checksum", required=True)
    args = parser.parse_args()
    report = diagnose_crosswalk(
        Path(args.raw_zip), Path(args.raw_checksum),
        Path(args.agg_zip), Path(args.agg_checksum),
        day=args.date, symbol=args.symbol,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
