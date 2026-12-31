"""Read-only bounded BTCUSDT order-book event scan around known age outliers.

Downloads are temporary. No trading, credentials, or retained raw archives.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from bybit_btc_daily_archive_audit import SYMBOL, archive_urls, download_archive


def _integer(value: Any) -> int:
    if type(value) is not int:
        raise ValueError("book_event_integer_field_required")
    return value


def scan_orderbook_event_window(
    path: Path, target_trade_timestamp_ms: int, window_ms: int = 20_000
) -> dict[str, Any]:
    """Retain every BTC snapshot/delta in +/- window_ms on each independent clock."""
    target = _integer(target_trade_timestamp_ms)
    width = _integer(window_ms)
    if target <= 0:
        raise ValueError("target_trade_timestamp_must_be_positive")
    if not 1 <= width <= 120_000:
        raise ValueError("window_ms_out_of_range")

    clocks: dict[str, list[dict[str, Any]]] = {"ts": [], "cts": []}
    skipped = {"non_book_or_foreign_symbol": 0}
    lower, upper = target - width, target + width

    with zipfile.ZipFile(path, "r") as archive:
        members = [item for item in archive.infolist() if not item.is_dir()]
        for member in members:
            with archive.open(member, "r") as raw:
                import io
                with io.TextIOWrapper(raw, encoding="utf-8") as stream:
                    for raw_line in stream:
                        if not raw_line.strip():
                            continue
                        message = json.loads(raw_line)
                        if not isinstance(message, dict):
                            raise ValueError("book_event_object_required")
                        if message.get("type") not in ("snapshot", "delta"):
                            skipped["non_book_or_foreign_symbol"] += 1
                            continue
                        data = message.get("data")
                        if not isinstance(data, dict) or data.get("s") != SYMBOL:
                            skipped["non_book_or_foreign_symbol"] += 1
                            continue

                        ts = _integer(message.get("ts", data.get("ts")))
                        cts = _integer(message.get("cts"))
                        update_id = _integer(data.get("u"))
                        sequence = _integer(data.get("seq"))
                        bids, asks = data.get("b"), data.get("a")
                        if not isinstance(bids, list) or not isinstance(asks, list):
                            raise ValueError("book_event_levels_must_be_arrays")

                        for clock, timestamp in (("ts", ts), ("cts", cts)):
                            if lower <= timestamp <= upper:
                                clocks[clock].append({
                                    "type": message["type"],
                                    "timestamp_ms": timestamp,
                                    "offset_from_trade_ms": timestamp - target,
                                    "update_id": update_id,
                                    "sequence": sequence,
                                    "best_bid": bids[:1],
                                    "best_ask": asks[:1],
                                })

    for clock in clocks:
        clocks[clock].sort(key=lambda event: event["timestamp_ms"])

    return {
        "window_start_ms": lower,
        "window_end_ms": upper,
        "clocks": {
            clock: {"event_count": len(events), "events": events}
            for clock, events in clocks.items()
        },
        "skipped": skipped,
    }


def run_event_window_scan(
    date_utc: str,
    target_trade_timestamp_ms: int,
    trade_match_id: str,
    window_ms: int = 20_000,
    timeout: float = 180.0,
) -> dict[str, Any]:
    try:
        parsed = dt.date.fromisoformat(date_utc)
    except (TypeError, ValueError) as exc:
        raise ValueError("archive_date_must_be_iso_utc_date") from exc
    if parsed.isoformat() != date_utc:
        raise ValueError("archive_date_must_be_iso_utc_date")
    if not isinstance(trade_match_id, str) or not trade_match_id.strip():
        raise ValueError("trade_match_id_required")
    if not math.isfinite(timeout) or not 0 < timeout <= 180:
        raise ValueError("timeout_out_of_range")

    _, book_url = archive_urls(date_utc)
    report: dict[str, Any] = {
        "schema_version": 1,
        "symbol": SYMBOL,
        "date_utc": date_utc,
        "target_trade_timestamp_ms": _integer(target_trade_timestamp_ms),
        "trade_match_id": trade_match_id,
        "window_ms_each_side": _integer(window_ms),
        "scope": "all BTCUSDT snapshot/delta messages within an inclusive bounded window on independent ts and cts clocks",
    }
    with tempfile.TemporaryDirectory(prefix="eva-bybit-event-window-") as directory:
        archive_path = Path(directory) / "orderbook.data.zip"
        report["download"] = download_archive(book_url, archive_path, timeout)
        report["scan"] = scan_orderbook_event_window(
            archive_path, target_trade_timestamp_ms, window_ms
        )
    counts = {
        clock: report["scan"]["clocks"][clock]["event_count"]
        for clock in ("ts", "cts")
    }
    report["event_counts_by_clock"] = counts
    report["overall_status"] = (
        "EVENT_WINDOW_SCAN_OK" if all(count > 0 for count in counts.values())
        else "REVIEW_REQUIRED"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True, help="UTC date, YYYY-MM-DD")
    parser.add_argument("--target-trade-timestamp-ms", required=True, type=int)
    parser.add_argument("--trade-match-id", required=True)
    parser.add_argument("--window-ms", type=int, default=20_000)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.timeout > 180:
        parser.error("--timeout must be >0 and <=180 seconds")
    try:
        report = run_event_window_scan(
            args.date, args.target_trade_timestamp_ms, args.trade_match_id,
            args.window_ms, args.timeout,
        )
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(rendered)
    print(rendered, end="")
    return 0 if report["overall_status"] == "EVENT_WINDOW_SCAN_OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
