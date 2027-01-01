"""Compare multi-day BTCUSDT trades with preceding reconstructed Bybit L2 books.

Historical/PAPER descriptive diagnostics only; never a fill or profitability simulator.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import io
import json
import math
import tempfile
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

from bybit_btc_daily_archive_audit import SYMBOL, download_archive
from bybit_btc_multi_day_archive_audit import (
    _trade_ms, _within_utc_day, assess_cross_day_ordering, build_date_range,
)
from bybit_btc_trade_book_price_match import match_trade_book_streams


def assess_day(audit: dict[str, Any], day: dt.date) -> dict[str, Any]:
    trade = audit.get("trade", {})
    book = audit.get("book", {})
    trade_bounds = (
        _within_utc_day(_trade_ms(trade.get("first_timestamp")), day)
        and _within_utc_day(_trade_ms(trade.get("last_timestamp")), day)
    )
    book_bounds = (
        _within_utc_day(book.get("first_ts"), day)
        and _within_utc_day(book.get("last_ts"), day, boundary_grace_ms=2_000)
        and _within_utc_day(book.get("first_cts"), day)
        and _within_utc_day(book.get("last_cts"), day, boundary_grace_ms=2_000)
    )
    trade_integrity = (
        audit.get("trade_checks_passed") is True
        and trade.get("trade_stream_fully_consumed") is True
        and trade.get("gzip_crc_checked") is True
    )
    snapshot_gap_events = book.get("snapshot_update_id_gap_events", 0)
    snapshot_ids_skipped = book.get("snapshot_update_ids_skipped", 0)
    snapshot_gap_events_valid = type(snapshot_gap_events) is int and snapshot_gap_events >= 0
    snapshot_ids_skipped_valid = type(snapshot_ids_skipped) is int and snapshot_ids_skipped >= 0
    uncertain_snapshot_trades = trade.get("trades_before_snapshot_replacement")
    uncertain_snapshot_trades_valid = (
        type(uncertain_snapshot_trades) is int and uncertain_snapshot_trades >= 0
    )
    snapshot_gap_ids_consistent = snapshot_gap_events != 0 or snapshot_ids_skipped == 0
    book_integrity = (
        audit.get("book_checks_passed") is True
        and book.get("book_stream_fully_consumed") is True
        and book.get("zip_crc_checked") is True
        and book.get("all_snapshot_comparisons_match") is True
        and book.get("final_snapshot_matches") is True
        and snapshot_gap_events_valid
        and snapshot_ids_skipped_valid
        and snapshot_gap_events == 0
        and snapshot_gap_ids_consistent
        and uncertain_snapshot_trades_valid
        and uncertain_snapshot_trades == 0
    )
    evidence_fields = (
        ("audit.trade_checks_passed", audit, "trade_checks_passed"),
        ("trade.trade_stream_fully_consumed", trade, "trade_stream_fully_consumed"),
        ("trade.gzip_crc_checked", trade, "gzip_crc_checked"),
        ("audit.book_checks_passed", audit, "book_checks_passed"),
        ("book.book_stream_fully_consumed", book, "book_stream_fully_consumed"),
        ("book.zip_crc_checked", book, "zip_crc_checked"),
        ("book.all_snapshot_comparisons_match", book, "all_snapshot_comparisons_match"),
        ("book.final_snapshot_matches", book, "final_snapshot_matches"),
    )
    failed_evidence_fields = [
        path for path, section, field in evidence_fields if section.get(field) is not True
    ]
    if not snapshot_gap_events_valid or snapshot_gap_events != 0:
        failed_evidence_fields.append("book.snapshot_update_id_gap_events")
    if (
        not snapshot_ids_skipped_valid
        or (snapshot_gap_events_valid and snapshot_gap_events == 0 and snapshot_ids_skipped != 0)
    ):
        failed_evidence_fields.append("book.snapshot_update_ids_skipped")
    if not uncertain_snapshot_trades_valid or uncertain_snapshot_trades != 0:
        failed_evidence_fields.append("trade.trades_before_snapshot_replacement")
    return {
        "trade_integrity_passed": bool(trade_integrity),
        "book_integrity_passed": bool(book_integrity),
        "utc_day_bounds_passed": bool(trade_bounds and book_bounds),
        "evidence_assessment_available": True,
        "failed_evidence_fields": failed_evidence_fields,
        "passed": bool(trade_integrity and book_integrity and trade_bounds and book_bounds),
    }


def unavailable_day_checks() -> dict[str, Any]:
    """Return a schema-stable fail-closed result when no audit was produced."""
    return {
        "trade_integrity_passed": False,
        "book_integrity_passed": False,
        "utc_day_bounds_passed": False,
        "evidence_assessment_available": False,
        "failed_evidence_fields": [],
        "passed": False,
    }


def _percent(value: int, total: int) -> float | None:
    return round(100.0 * value / total, 4) if total else None


def aggregate_price_match_days(day_reports: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {
        "trade_rows": 0,
        "invalid_trade_rows": 0,
        "trades_before_first_book": 0,
        "trades_with_preceding_book": 0,
        "orderbook_messages": 0,
        "snapshot_count": 0,
        "delta_count": 0,
        "snapshot_update_id_gap_events": 0,
        "snapshot_update_ids_skipped": 0,
        "invalid_snapshot_gap_counter_values": 0,
        "rpi_value_counts": Counter(),
        "by_side": {
            side: {
                "trades": 0, "price_in_opposite_book": 0,
                "price_at_best_opposite": 0, "price_at_or_beyond_best_opposite": 0,
                "no_opposite_book": 0, "quote_age_ms_sum": 0, "quote_age_ms_max": None,
                "freshness": {
                    str(window): {
                        "trades": 0, "price_in_opposite_book": 0,
                        "price_at_best_opposite": 0,
                        "price_at_or_beyond_best_opposite": 0,
                    }
                    for window in (10, 50, 100, 250, 500, 1000)
                },
            }
            for side in ("Buy", "Sell")
        },
    }
    for item in day_reports:
        audit = item.get("audit", {})
        trade = audit.get("trade", {})
        book = audit.get("book", {})
        result["trade_rows"] += trade.get("row_count", 0)
        result["invalid_trade_rows"] += trade.get("invalid_rows", 0)
        result["trades_before_first_book"] += trade.get("trades_before_first_book", 0)
        result["trades_with_preceding_book"] += trade.get("trades_with_preceding_book", 0)
        result["orderbook_messages"] += book.get("message_count", 0)
        result["snapshot_count"] += book.get("snapshot_count", 0)
        result["delta_count"] += book.get("delta_count", 0)
        for field in ("snapshot_update_id_gap_events", "snapshot_update_ids_skipped"):
            value = book.get(field, 0)
            if type(value) is int and value >= 0:
                result[field] += value
            else:
                # Preserve a usable aggregate while exposing malformed source evidence.
                result["invalid_snapshot_gap_counter_values"] += 1
        result["rpi_value_counts"].update(trade.get("rpi_value_counts", {}))
        for side in ("Buy", "Sell"):
            source = trade.get("by_side", {}).get(side, {})
            target = result["by_side"][side]
            for key in ("trades", "price_in_opposite_book", "price_at_best_opposite",
                        "price_at_or_beyond_best_opposite", "no_opposite_book",
                        "quote_age_ms_sum"):
                target[key] += source.get(key, 0)
            source_max = source.get("quote_age_ms_max")
            if source_max is not None:
                target["quote_age_ms_max"] = (
                    source_max if target["quote_age_ms_max"] is None
                    else max(target["quote_age_ms_max"], source_max)
                )
            for window, counts in target["freshness"].items():
                source_counts = source.get("freshness", {}).get(window, {})
                for key in counts:
                    counts[key] += source_counts.get(key, 0)
    for values in result["by_side"].values():
        denominator = values["trades"]
        values["quote_age_ms_avg"] = (
            round(values["quote_age_ms_sum"] / denominator, 4) if denominator else None
        )
        for counts in values["freshness"].values():
            fresh_denominator = counts["trades"]
            counts["price_in_opposite_book_pct"] = _percent(
                counts["price_in_opposite_book"], fresh_denominator
            )
            counts["price_at_best_opposite_pct"] = _percent(
                counts["price_at_best_opposite"], fresh_denominator
            )
            counts["price_at_or_beyond_best_opposite_pct"] = _percent(
                counts["price_at_or_beyond_best_opposite"], fresh_denominator
            )
        values["price_in_opposite_book_pct"] = _percent(
            values["price_in_opposite_book"], denominator
        )
        values["price_at_best_opposite_pct"] = _percent(
            values["price_at_best_opposite"], denominator
        )
        values["price_at_or_beyond_best_opposite_pct"] = _percent(
            values["price_at_or_beyond_best_opposite"], denominator
        )
    result["rpi_value_counts"] = dict(result["rpi_value_counts"])
    return result


def aggregate_daily_price_match_days(day_reports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Retain independently weighted per-day diagnostics beside the pooled totals."""
    return [
        {
            "date_utc": item.get("date_utc"),
            "aggregates": aggregate_price_match_days([item]),
        }
        for item in day_reports
    ]

def aggregate_causal_markout_days(day_reports: list[dict[str, Any]]) -> dict[str, Any]:
    """Pool per-day markout sums without averaging rounded daily means."""
    pooled: dict[str, Any] = {}
    count_fields = (
        "trades_considered", "resolved_trades", "unresolved_trades",
        "invalid_entry_book", "positive_gross_count", "positive_net_count",
    )
    sum_fields = (
        "gross_markout_bps_sum", "net_markout_bps_sum",
        "entry_quote_age_ms_sum", "entry_spread_bps_sum",
        "exit_quote_delay_ms_sum",
    )
    for day in day_reports:
        for horizon, source in day.get("audit", {}).get("markouts", {}).items():
            target = pooled.setdefault(horizon, {
                "horizon_ms": source["horizon_ms"],
                "cost_model": source["cost_model"],
                "interpretation": source["interpretation"],
                "by_side": {
                    side: {
                        **{field: 0 for field in count_fields},
                        **{field: 0.0 for field in sum_fields},
                        "max_exit_quote_delay_ms": None,
                    }
                    for side in ("Buy", "Sell")
                },
            })
            for side in ("Buy", "Sell"):
                src = source["by_side"][side]
                dst = target["by_side"][side]
                for field in count_fields:
                    dst[field] += src[field]
                for field in sum_fields:
                    dst[field] += src[field]
                maximum = src["max_exit_quote_delay_ms"]
                if maximum is not None:
                    dst["max_exit_quote_delay_ms"] = (
                        maximum if dst["max_exit_quote_delay_ms"] is None
                        else max(dst["max_exit_quote_delay_ms"], maximum)
                    )

    for target in pooled.values():
        for side, values in target["by_side"].items():
            resolved = values["resolved_trades"]
            considered = values["trades_considered"]
            values["coverage_pct"] = _percent(resolved, considered)
            values["mean_gross_markout_bps"] = (
                round(values["gross_markout_bps_sum"] / resolved, 4)
                if resolved else None
            )
            values["mean_net_after_assumed_cost_bps"] = (
                round(values["net_markout_bps_sum"] / resolved, 4)
                if resolved else None
            )
            values["positive_gross_pct"] = _percent(
                values["positive_gross_count"], resolved
            )
            values["positive_net_after_assumed_cost_pct"] = _percent(
                values["positive_net_count"], resolved
            )
            values["mean_entry_quote_age_ms"] = (
                round(values["entry_quote_age_ms_sum"] / resolved, 4)
                if resolved else None
            )
            values["mean_entry_spread_bps"] = (
                round(values["entry_spread_bps_sum"] / resolved, 4)
                if resolved else None
            )
            values["mean_exit_quote_delay_ms"] = (
                round(values["exit_quote_delay_ms_sum"] / resolved, 4)
                if resolved else None
            )
            values["max_exit_quote_delay_ms"] = values["max_exit_quote_delay_ms"]
    return pooled


def run_multi_day_price_match(
    start_date: str, days: int = 3, timeout: float = 180.0,
    markout_horizons_ms: tuple[int, ...] = (),
) -> dict[str, Any]:
    if not isinstance(markout_horizons_ms, tuple) or any(
        type(value) is not int or value <= 0 for value in markout_horizons_ms
    ) or tuple(sorted(set(markout_horizons_ms))) != markout_horizons_ms:
        raise ValueError("markout_horizons_must_be_sorted_unique_positive_integers")
    dates = build_date_range(start_date, days)
    report: dict[str, Any] = {
        "schema_version": 1,
        "symbol": SYMBOL,
        "start_date_utc": dates[0].isoformat(),
        "end_date_utc": dates[-1].isoformat(),
        "day_count": len(dates),
        "depth": 200,
        "clock": "cts",
        "scope": (
            "preceding-book price presence plus optional event-time future visible top-of-book "
            "markout diagnostics"
        ),
        "interpretation": (
            "Price presence and markouts are descriptive event-study proxies, not realized fills, "
            "queue estimates, or strategy profitability."
        ),
        "markout_horizons_ms": list(markout_horizons_ms),
        "days": [],
        "overall_status": "REVIEW_REQUIRED",
        "retained_archive_bytes": 0,
    }
    with tempfile.TemporaryDirectory(prefix="eva-bybit-btc-multiday-price-match-") as directory:
        root = Path(directory)
        for day in dates:
            day_key = day.isoformat()
            trade_url = f"https://public.bybit.com/trading/{SYMBOL}/{SYMBOL}{day:%Y-%m-%d}.csv.gz"
            book_url = (
                "https://quote-saver.bycsi.com/orderbook/linear/"
                f"{SYMBOL}/{day:%Y-%m-%d}_{SYMBOL}_ob200.data.zip"
            )
            item: dict[str, Any] = {"date_utc": day_key}
            trade_path = root / f"{day_key}-trades.csv.gz"
            book_path = root / f"{day_key}-orderbook.data.zip"
            try:
                item["orderbook_download"] = download_archive(book_url, book_path, timeout)
                item["trades_download"] = download_archive(trade_url, trade_path, timeout)
                with zipfile.ZipFile(book_path, "r") as archive:
                    members = [member for member in archive.infolist() if not member.is_dir()]
                    if len(members) != 1:
                        raise ValueError(f"expected_one_orderbook_member_found_{len(members)}")
                    with archive.open(members[0], "r") as raw:
                        with io.TextIOWrapper(raw, encoding="utf-8") as book_stream:
                            with gzip.open(trade_path, "rt", encoding="utf-8", newline="") as trade_stream:
                                item["audit"] = match_trade_book_streams(
                                    trade_stream, book_stream, depth=200,
                                    markout_horizons_ms=markout_horizons_ms,
                                )
                    item["orderbook_member"] = members[0].filename
                item["gzip_crc_checked"] = (
                    item["audit"].get("trade", {}).get("gzip_crc_checked") is True
                )
                item["zip_crc_checked"] = (
                    item["audit"].get("book", {}).get("zip_crc_checked") is True
                )
                item["checks"] = assess_day(item["audit"], day)
            except Exception as exc:
                item["error"] = f"{type(exc).__name__}:{exc}"
                item["checks"] = unavailable_day_checks()
            report["days"].append(item)

    report["aggregates"] = aggregate_price_match_days(report["days"])
    report["daily_aggregates"] = aggregate_daily_price_match_days(report["days"])
    if markout_horizons_ms:
        report["markout_aggregates"] = aggregate_causal_markout_days(report["days"])
    report["all_daily_checks_passed"] = all(
        item.get("checks", {}).get("passed") is True for item in report["days"]
    )
    chronology_inputs = []
    for item in report["days"]:
        audit = item.get("audit", {})
        trade = audit.get("trade", {})
        book = audit.get("book", {})
        chronology_inputs.append({
            "trades_audit": {
                "first_timestamp": trade.get("first_timestamp"),
                "last_timestamp": trade.get("last_timestamp"),
            },
            "orderbook_audit": {
                "first_timestamp": book.get("first_ts"),
                "last_timestamp": book.get("last_ts"),
                "first_cts": book.get("first_cts"),
                "last_cts": book.get("last_cts"),
            },
        })
    report["cross_day_chronology"] = assess_cross_day_ordering(chronology_inputs)
    report["overall_status"] = (
        "MULTI_DAY_TRADE_BOOK_MATCH_AUDIT_OK"
        if report["all_daily_checks_passed"]
        and report["cross_day_chronology"]["passed"]
        and len(report["days"]) == len(dates)
        else "REVIEW_REQUIRED"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", required=True, help="First UTC day, YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument(
        "--markout-horizon-ms", type=int, action="append", default=[],
        help="Optional future-book horizon in milliseconds; may be repeated in ascending order",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.timeout > 180:
        parser.error("--timeout must be >0 and <=180 seconds")
    try:
        report = run_multi_day_price_match(
            args.start_date, args.days, args.timeout,
            markout_horizons_ms=tuple(args.markout_horizon_ms),
        )
    except ValueError as exc:
        parser.error(str(exc))
    report["checked_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(rendered)
    print(rendered, end="")
    return 0 if report["overall_status"] == "MULTI_DAY_TRADE_BOOK_MATCH_AUDIT_OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
