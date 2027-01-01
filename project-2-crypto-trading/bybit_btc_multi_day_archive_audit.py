"""Audit multiple consecutive public Bybit BTCUSDT archive days.

Historical/PAPER data quality only. Downloads are temporary and are never retained.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from bybit_btc_daily_archive_audit import (
    SYMBOL,
    audit_orderbook_archive,
    audit_trade_archive,
    download_archive,
)


def build_date_range(start_date: str, days: int) -> list[dt.date]:
    try:
        start = dt.date.fromisoformat(start_date)
    except ValueError as exc:
        raise ValueError("start_date_must_be_iso_date") from exc
    if not 2 <= days <= 7:
        raise ValueError("days_must_be_between_2_and_7")
    return [start + dt.timedelta(days=offset) for offset in range(days)]


def _trade_ms(value: Any) -> int | None:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if not number.is_finite() or number <= 0:
        return None
    return int(number * Decimal(1000))


def assess_day(trades: dict[str, Any], book: dict[str, Any]) -> dict[str, Any]:
    alignment = trades.get("clock_alignment", {})
    alignment_ok = (
        trades.get("clock_alignment_valid") is True
        and alignment.get("ts", {}).get("matched_trades", 0) > 0
        and alignment.get("cts", {}).get("matched_trades", 0) > 0
    )
    trade_ok = (
        trades.get("schema_ok") is True
        and trades.get("row_count", 0) > 0
        and trades.get("invalid_rows", 0) == 0
        and trades.get("symbol_mismatches", 0) == 0
        and trades.get("timestamp_regressions", 0) == 0
        and alignment_ok
    )
    book_ok = (
        book.get("schema_observed") is True
        and book.get("message_count", 0) > 0
        and book.get("parse_errors", 0) == 0
        and book.get("symbol_mismatches", 0) == 0
        and book.get("missing_fields", 0) == 0
        and book.get("timestamp_regressions", 0) == 0
        and book.get("cts_regressions", 0) == 0
        and book.get("update_id_regressions", 0) == 0
        and book.get("sequence_regressions", 0) == 0
        and book.get("message_types", {}).get("snapshot", 0) > 0
        and book.get("message_types", {}).get("delta", 0) > 0
    )
    return {
        "trade_stream_basic_checks_passed": bool(trade_ok),
        "orderbook_stream_basic_checks_passed": bool(book_ok),
        "clock_alignment_passed": bool(alignment_ok),
        "passed": bool(trade_ok and book_ok),
    }


def assess_cross_day_ordering(day_reports: list[dict[str, Any]]) -> dict[str, Any]:
    checks = {"trade_timestamps": True, "book_ts": True, "book_cts": True}
    previous: dict[str, int] = {}
    for item in day_reports:
        trades = item.get("trades_audit", {})
        book = item.get("orderbook_audit", {})
        current = {
            "trade_timestamps": _trade_ms(trades.get("first_timestamp")),
            "trade_last": _trade_ms(trades.get("last_timestamp")),
            "book_ts": book.get("first_timestamp"),
            "book_ts_last": book.get("last_timestamp"),
            "book_cts": book.get("first_cts"),
            "book_cts_last": book.get("last_cts"),
        }
        pairs = (
            ("trade_timestamps", current["trade_timestamps"], current["trade_last"]),
            ("book_ts", current["book_ts"], current["book_ts_last"]),
            ("book_cts", current["book_cts"], current["book_cts_last"]),
        )
        for name, first, last in pairs:
            if type(first) is not int or type(last) is not int or first <= 0 or last < first:
                checks[name] = False
                continue
            if name in previous:
                # Trade files are disjoint by UTC day. Order-book archives
                # intentionally repeat the exact boundary event in adjacent files.
                regressed = (
                    first <= previous[name]
                    if name == "trade_timestamps"
                    else first < previous[name]
                )
                if regressed:
                    checks[name] = False
            previous[name] = last
    return {"checks": checks, "passed": all(checks.values())}


def _within_utc_day(value_ms: Any, day: dt.date, boundary_grace_ms: int = 0) -> bool:
    if type(value_ms) is not int or not 0 <= boundary_grace_ms <= 2_000:
        return False
    start = int(dt.datetime.combine(day, dt.time(), tzinfo=dt.timezone.utc).timestamp() * 1000)
    return start <= value_ms < start + 86_400_000 + boundary_grace_ms


def run_multi_day_audit(start_date: str, days: int = 3, timeout: float = 180.0) -> dict[str, Any]:
    dates = build_date_range(start_date, days)
    report: dict[str, Any] = {
        "schema_version": 1,
        "symbol": SYMBOL,
        "start_date_utc": dates[0].isoformat(),
        "end_date_utc": dates[-1].isoformat(),
        "day_count": len(dates),
        "scope": "consecutive daily trade and L2 archives; schema, integrity, clock alignment and cross-day chronology",
        "days": [],
        "overall_status": "REVIEW_REQUIRED",
        "retained_archive_bytes": 0,
    }
    with tempfile.TemporaryDirectory(prefix="eva-bybit-btc-multiday-") as directory:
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
            ts_values = cts_values = None
            try:
                item["orderbook_download"] = download_archive(book_url, book_path, timeout)
                book_report = audit_orderbook_archive(book_path)
                ts_values = book_report.pop("_clock_ts_values")
                cts_values = book_report.pop("_clock_cts_values")
                item["orderbook_audit"] = book_report
            except Exception as exc:
                item["orderbook_error"] = f"{type(exc).__name__}:{exc}"
            try:
                item["trades_download"] = download_archive(trade_url, trade_path, timeout)
                item["trades_audit"] = audit_trade_archive(
                    trade_path, SYMBOL, ts_values, cts_values
                )
            except Exception as exc:
                item["trades_error"] = f"{type(exc).__name__}:{exc}"

            trades = item.get("trades_audit", {})
            book = item.get("orderbook_audit", {})
            item["checks"] = assess_day(trades, book)
            trade_first = _trade_ms(trades.get("first_timestamp"))
            trade_last = _trade_ms(trades.get("last_timestamp"))
            item["utc_day_bounds_passed"] = (
                _within_utc_day(trade_first, day)
                and _within_utc_day(trade_last, day)
                and _within_utc_day(book.get("first_timestamp"), day)
                and _within_utc_day(book.get("last_timestamp"), day, boundary_grace_ms=2_000)
                and _within_utc_day(book.get("first_cts"), day)
                and _within_utc_day(book.get("last_cts"), day, boundary_grace_ms=2_000)
            )
            report["days"].append(item)

    chronology = assess_cross_day_ordering(report["days"])
    report["cross_day_chronology"] = chronology
    all_days_ok = all(
        item.get("checks", {}).get("passed") is True
        and item.get("utc_day_bounds_passed") is True
        for item in report["days"]
    )
    report["all_daily_checks_passed"] = all_days_ok
    report["overall_status"] = (
        "MULTI_DAY_ARCHIVE_CLOCK_AUDIT_OK"
        if all_days_ok and chronology["passed"]
        else "REVIEW_REQUIRED"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", required=True, help="First UTC day, YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.timeout > 180:
        parser.error("--timeout must be >0 and <=180 seconds")
    try:
        report = run_multi_day_audit(args.start_date, args.days, args.timeout)
    except ValueError as exc:
        parser.error(str(exc))
    report["checked_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(rendered)
    print(rendered, end="")
    return 0 if report["overall_status"] == "MULTI_DAY_ARCHIVE_CLOCK_AUDIT_OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
