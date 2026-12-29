"""Audit whether uncovered daily raw trades are covered by the preceding day's aggTrades archive.

This is an evidence-only cross-day ID-range check. It does not infer trade types
or change the existing per-day coverage gate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

from diagnose_aggtrade_rawtrade_crosswalk import _agg_trade_rows


def match_samples_to_aggregate_ranges(samples: list[dict], aggregate_rows: Iterable) -> dict:
    ids = [row.get("trade_id") for row in samples]
    if any(type(value) is not int or value < 0 for value in ids):
        raise ValueError("invalid_sample_trade_id")
    if ids != sorted(ids) or len(ids) != len(set(ids)):
        raise ValueError("sample_trade_ids_not_strictly_increasing")
    if any(row.get("bucket") != "before" for row in samples):
        raise ValueError("sample_contains_nonleading_uncovered_row")

    matches = {}
    index = 0
    previous_first = None
    previous_last = None
    for aggregate in aggregate_rows:
        first_id = aggregate.first_trade_id
        last_id = aggregate.last_trade_id
        if first_id > last_id or (previous_first is not None and first_id <= previous_first):
            raise ValueError("aggregate_id_ranges_not_increasing")
        if previous_last is not None and first_id <= previous_last:
            raise ValueError("aggregate_id_ranges_overlap")
        previous_first, previous_last = first_id, last_id

        while index < len(ids) and ids[index] < first_id:
            index += 1
        while index < len(ids) and ids[index] <= last_id:
            matches[ids[index]] = {
                "agg_trade_id": aggregate.agg_id,
                "first_trade_id": first_id,
                "last_trade_id": last_id,
                "timestamp_ms": aggregate.timestamp_us // 1000,
                "price": str(aggregate.price),
                "quantity": str(aggregate.quantity),
                "buyer_maker": aggregate.buyer_maker,
            }
            index += 1
    return {
        "covered": matches,
        "uncovered_trade_ids": [trade_id for trade_id in ids if trade_id not in matches],
    }


def audit_report(report_path: Path, previous_agg_zip: Path, previous_agg_checksum: Path,
                 previous_agg_day: str, symbol: str = "BTCUSDT") -> dict:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    raw_day = report.get("date_utc")
    if report.get("symbol") != symbol or report.get("raw_uncovered_sample_truncated") is not False:
        raise ValueError("invalid_or_truncated_crosswalk_report")
    samples = report.get("raw_uncovered_sample")
    if not isinstance(samples, list) or report.get("raw_uncovered_count") != len(samples):
        raise ValueError("crosswalk_sample_count_mismatch")
    if any(row.get("bucket") != "before" for row in samples):
        raise ValueError("crosswalk_sample_not_all_leading")
    aggregates, archive_sha = _agg_trade_rows(
        previous_agg_zip, previous_agg_checksum, previous_agg_day, symbol
    )
    result = match_samples_to_aggregate_ranges(samples, aggregates)
    return {
        "symbol": symbol,
        "raw_day_utc": raw_day,
        "previous_agg_day_utc": previous_agg_day,
        "raw_uncovered_count": len(samples),
        "previous_agg_archive_sha256": archive_sha,
        "covered_by_previous_day_aggtrade_range_count": len(result["covered"]),
        "not_covered_by_previous_day_aggtrade_range_count": len(result["uncovered_trade_ids"]),
        "covered": result["covered"],
        "still_uncovered_trade_ids": result["uncovered_trade_ids"],
        "interpretation": (
            "All sampled raw IDs are covered by the previous day's aggTrades ranges; "
            "this supports a daily archive-boundary partition explanation, not a trade-type label."
            if not result["uncovered_trade_ids"] and samples else
            "Some sampled raw IDs are not covered by the previous day's aggTrades ranges; "
            "they remain unclassified and require further evidence."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--previous-agg-zip", type=Path, required=True)
    parser.add_argument("--previous-agg-checksum", type=Path, required=True)
    parser.add_argument("--previous-agg-date", required=True)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit_report(
        args.report, args.previous_agg_zip, args.previous_agg_checksum,
        args.previous_agg_date, args.symbol,
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
