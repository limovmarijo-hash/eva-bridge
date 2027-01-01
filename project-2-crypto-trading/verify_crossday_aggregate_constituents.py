"""Verify full raw-trade constituents of aggregates crossing UTC archive boundaries."""
from __future__ import annotations
import argparse
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path
from typing import Iterable
from diagnose_aggtrade_rawtrade_crosswalk import _agg_trade_rows, _raw_trade_rows


def _utc_day(timestamp_ms: int) -> str:
    return dt.datetime.fromtimestamp(timestamp_ms / 1000, tz=dt.timezone.utc).date().isoformat()


def verify_aggregate_constituents(aggregate: dict, previous_rows: list[dict],
                                  current_rows: list[dict], previous_day: str,
                                  current_day: str) -> dict:
    first_id, last_id = aggregate["first_trade_id"], aggregate["last_trade_id"]
    timestamp_ms = aggregate["timestamp_ms"]
    if type(first_id) is not int or type(last_id) is not int or first_id < 0 or last_id < first_id:
        raise ValueError("invalid_aggregate_id_range")
    if type(timestamp_ms) is not int:
        raise ValueError("invalid_aggregate_timestamp")
    if dt.date.fromisoformat(current_day) - dt.date.fromisoformat(previous_day) != dt.timedelta(days=1):
        raise ValueError("raw_archive_days_not_consecutive")
    if _utc_day(timestamp_ms) != previous_day:
        raise ValueError("aggregate_timestamp_not_on_previous_day")

    previous_selected = [row for row in previous_rows if first_id <= row["trade_id"] <= last_id]
    current_selected = [row for row in current_rows if first_id <= row["trade_id"] <= last_id]
    combined = sorted(previous_selected + current_selected, key=lambda row: row["trade_id"])
    if [row["trade_id"] for row in combined] != list(range(first_id, last_id + 1)):
        raise ValueError("aggregate_constituent_ids_not_complete")
    if not previous_selected or not current_selected:
        raise ValueError("aggregate_does_not_span_both_utc_days")

    price = Decimal(str(aggregate["price"]))
    quantity = Decimal(str(aggregate["quantity"]))
    quote_quantity = price * quantity
    quantity_sum = sum((row["quantity"] for row in combined), Decimal(0))
    quote_sum = sum((row["quote_quantity"] for row in combined), Decimal(0))
    deltas = []
    for row in previous_selected:
        if _utc_day(row["timestamp_ms"]) != previous_day:
            raise ValueError("previous_raw_archive_timestamp_day_mismatch")
    for row in current_selected:
        if _utc_day(row["timestamp_ms"]) != current_day:
            raise ValueError("current_raw_archive_timestamp_day_mismatch")
    for row in combined:
        if row["price"] != price:
            raise ValueError("aggregate_constituent_price_mismatch")
        if row["buyer_maker"] is not aggregate["buyer_maker"]:
            raise ValueError("aggregate_constituent_side_mismatch")
        delta = row["timestamp_ms"] - timestamp_ms
        if not 0 <= delta < 100:
            raise ValueError("aggregate_constituent_outside_100ms_window")
        deltas.append(delta)
    if quantity_sum != quantity:
        raise ValueError("aggregate_constituent_quantity_mismatch")
    if quote_sum != quote_quantity:
        raise ValueError("aggregate_constituent_quote_quantity_mismatch")
    return {
        "aggregate_trade_id": aggregate["agg_trade_id"],
        "first_trade_id": first_id, "last_trade_id": last_id,
        "constituent_count": len(combined),
        "previous_day_constituents": len(previous_selected),
        "current_day_constituents": len(current_selected),
        "aggregate_timestamp_ms": timestamp_ms,
        "constituent_delta_ms_min": min(deltas),
        "constituent_delta_ms_max": max(deltas),
        "quantity_sum": str(quantity_sum), "aggregate_quantity": str(quantity),
        "quote_quantity_sum": str(quote_sum), "aggregate_quote_quantity": str(quote_quantity),
        "price_and_taking_side_match": True,
        "all_constituent_timestamps_within_100ms": True,
    }


def _select_rows(rows: Iterable[dict], ranges: list[tuple[int, int, int]]) -> dict[int, list[dict]]:
    selected = {agg_id: [] for agg_id, _, _ in ranges}
    ordered = sorted(ranges, key=lambda item: item[1])
    index = 0
    previous_last = None
    for _, first_id, last_id in ordered:
        if first_id > last_id or (previous_last is not None and first_id <= previous_last):
            raise ValueError("aggregate_ranges_invalid_or_overlapping")
        previous_last = last_id
    for row in rows:
        trade_id = row["trade_id"]
        while index < len(ordered) and trade_id > ordered[index][2]:
            index += 1
        if index >= len(ordered):
            break
        agg_id, first_id, last_id = ordered[index]
        if first_id <= trade_id <= last_id:
            selected[agg_id].append(row)
    return selected


def audit_report(crossday_report: Path, previous_raw_zip: Path, previous_raw_checksum: Path,
                 previous_raw_day: str, current_raw_zip: Path, current_raw_checksum: Path,
                 current_raw_day: str, previous_agg_zip: Path, previous_agg_checksum: Path,
                 previous_agg_day: str, symbol: str = "BTCUSDT") -> dict:
    crossday = json.loads(crossday_report.read_text(encoding="utf-8"))
    if crossday.get("symbol") != symbol or crossday.get("raw_day_utc") != current_raw_day:
        raise ValueError("crossday_report_identity_mismatch")
    if crossday.get("previous_agg_day_utc") != previous_agg_day or previous_agg_day != previous_raw_day:
        raise ValueError("previous_day_identity_mismatch")
    covered = crossday.get("covered")
    if crossday.get("still_uncovered_trade_ids") != []:
        raise ValueError("crossday_id_ranges_not_fully_covered")
    if not isinstance(covered, dict) or not covered or crossday.get("raw_uncovered_count") != len(covered):
        raise ValueError("crossday_coverage_map_missing_or_incomplete")

    groups = {}
    for raw_id, metadata in covered.items():
        if not isinstance(metadata, dict) or not raw_id.isdigit() or type(metadata.get("agg_trade_id")) is not int:
            raise ValueError("invalid_crossday_coverage_entry")
        agg_id = metadata["agg_trade_id"]
        if agg_id in groups and groups[agg_id] != metadata:
            raise ValueError("aggregate_metadata_inconsistent_across_sample_ids")
        groups[agg_id] = metadata

    agg_rows, agg_sha = _agg_trade_rows(previous_agg_zip, previous_agg_checksum, previous_agg_day, symbol)
    if crossday.get("previous_agg_archive_sha256") != agg_sha:
        raise ValueError("previous_aggregate_archive_sha_mismatch")
    wanted = set(groups)
    actual = {}
    for row in agg_rows:
        if row.agg_id in wanted:
            actual[row.agg_id] = {
                "agg_trade_id": row.agg_id, "first_trade_id": row.first_trade_id,
                "last_trade_id": row.last_trade_id, "timestamp_ms": row.timestamp_us // 1000,
                "price": str(row.price), "quantity": str(row.quantity), "buyer_maker": row.buyer_maker,
            }
    if set(actual) != wanted:
        raise ValueError("covered_aggregate_rows_missing_from_archive")
    if any(actual[key] != value for key, value in groups.items()):
        raise ValueError("crossday_metadata_differs_from_verified_archive")

    ranges = [(key, value["first_trade_id"], value["last_trade_id"]) for key, value in actual.items()]
    previous_rows, previous_sha = _raw_trade_rows(previous_raw_zip, previous_raw_checksum, previous_raw_day, symbol)
    current_rows, current_sha = _raw_trade_rows(current_raw_zip, current_raw_checksum, current_raw_day, symbol)
    previous_selected = _select_rows(previous_rows, ranges)
    current_selected = _select_rows(current_rows, ranges)
    sample_ids = {key: set() for key in wanted}
    for raw_id, metadata in covered.items():
        sample_ids[metadata["agg_trade_id"]].add(int(raw_id))

    results = []
    for agg_id in sorted(wanted):
        current_ids = {row["trade_id"] for row in current_selected[agg_id]}
        if not sample_ids[agg_id].issubset(current_ids):
            raise ValueError("sampled_current_day_trade_missing_from_raw_archive")
        results.append(verify_aggregate_constituents(
            actual[agg_id], previous_selected[agg_id], current_selected[agg_id],
            previous_raw_day, current_raw_day,
        ))
    return {
        "symbol": symbol, "previous_raw_day_utc": previous_raw_day,
        "current_raw_day_utc": current_raw_day, "previous_agg_day_utc": previous_agg_day,
        "previous_raw_archive_sha256": previous_sha, "current_raw_archive_sha256": current_sha,
        "previous_agg_archive_sha256": agg_sha,
        "sampled_current_day_raw_trade_count": len(covered),
        "cross_boundary_aggregate_count": len(results),
        "constituent_count": sum(item["constituent_count"] for item in results),
        "previous_day_constituent_count": sum(item["previous_day_constituents"] for item in results),
        "current_day_constituent_count": sum(item["current_day_constituents"] for item in results),
        "aggregates": results,
        "interpretation": "The exact raw rows on both sides of each UTC boundary fully reconstruct the matched preceding-day aggregate quantities, prices, taking sides, ID ranges, and sub-100ms timestamps. This is direct constituent-level evidence for these four samples only.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("crossday-report", "previous-raw-zip", "previous-raw-checksum", "previous-raw-date",
                 "current-raw-zip", "current-raw-checksum", "current-raw-date",
                 "previous-agg-zip", "previous-agg-checksum", "previous-agg-date"):
        parser.add_argument("--" + name, required=True, type=Path if name.endswith(("report", "zip", "checksum")) else str)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit_report(
        args.crossday_report, args.previous_raw_zip, args.previous_raw_checksum, args.previous_raw_date,
        args.current_raw_zip, args.current_raw_checksum, args.current_raw_date,
        args.previous_agg_zip, args.previous_agg_checksum, args.previous_agg_date, args.symbol,
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
