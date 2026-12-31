"""Read-only bounded BTCUSDT order-book event scan around known age outliers.

Downloads are temporary. No trading, credentials, or retained raw archives.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import math
import tempfile
import zipfile
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from typing import Any

from bybit_btc_daily_archive_audit import SYMBOL, archive_urls, download_archive


def _integer(value: Any) -> int:
    if type(value) is not int:
        raise ValueError("book_event_integer_field_required")
    return value


def _reject_nonstandard_json_constant(value: str) -> None:
    """Reject NaN and Infinity tokens, which are not valid JSON constants."""
    raise ValueError("nonstandard_json_constant")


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
                        message = json.loads(
                            raw_line,
                            parse_constant=_reject_nonstandard_json_constant,
                        )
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



def _trade_timestamp_ms(value: Any) -> Decimal:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("trade_timestamp_invalid") from None
    if not number.is_finite() or number <= 0:
        raise ValueError("trade_timestamp_invalid")
    # Multiplication uses the active Decimal context and can round long valid
    # source timestamps. Shift the exponent directly to preserve every digit.
    sign, digits, exponent = number.as_tuple()
    return Decimal((sign, digits, exponent + 3))


def scan_trades_inside_book_gaps(
    path: Path, intervals: dict[str, tuple[int, int]]
) -> dict[str, Any]:
    """Summarize every BTC trade inside each clock's inclusive book-event gap."""
    if set(intervals) != {"ts", "cts"}:
        raise ValueError("both_clock_intervals_required")
    summaries: dict[str, dict[str, Any]] = {}
    last_timestamp: dict[str, Decimal | None] = {"ts": None, "cts": None}
    for clock, bounds in intervals.items():
        if (
            not isinstance(bounds, tuple) or len(bounds) != 2
            or type(bounds[0]) is not int or type(bounds[1]) is not int
            or bounds[0] <= 0 or bounds[1] < bounds[0]
        ):
            raise ValueError("trade_gap_interval_invalid")
        summaries[clock] = {
            "interval_start_ms": bounds[0],
            "interval_end_ms": bounds[1],
            "trade_count": 0,
            "side_counts": {"Buy": 0, "Sell": 0},
            "total_size_by_side": {"Buy": Decimal(0), "Sell": Decimal(0)},
            "price_min": None,
            "price_max": None,
            "first_trade": None,
            "last_trade": None,
        }

    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        try:
            fieldnames = reader.fieldnames or []
        except (csv.Error, UnicodeError):
            raise ValueError("trade_archive_row_invalid") from None
        required = {"timestamp", "symbol", "side", "size", "price", "trdMatchID"}
        if len(fieldnames) != len(set(fieldnames)) or not required.issubset(set(fieldnames)):
            raise ValueError("trade_archive_schema_invalid")
        try:
            for row in reader:
                # DictReader stores surplus columns under the None key; do not silently discard them.
                if None in row or None in row.values():
                    raise ValueError("trade_archive_row_invalid")
                symbol = row.get("symbol")
                if not isinstance(symbol, str) or not symbol.strip() or symbol != symbol.strip():
                    raise ValueError("trade_archive_row_invalid")
                if symbol != SYMBOL:
                    continue
                timestamp = _trade_timestamp_ms(row.get("timestamp"))
                for clock, (lower, upper) in intervals.items():
                    if not lower <= timestamp <= upper:
                        continue
                    previous = last_timestamp[clock]
                    if previous is not None and timestamp < previous:
                        raise ValueError("trade_timestamp_regression_inside_gap")
                    last_timestamp[clock] = timestamp
                    side = row.get("side")
                    if side not in ("Buy", "Sell"):
                        raise ValueError("trade_side_invalid_inside_gap")
                    try:
                        price = Decimal(row["price"])
                        size = Decimal(row["size"])
                    except (KeyError, InvalidOperation, TypeError):
                        raise ValueError("trade_numeric_field_invalid_inside_gap") from None
                    if not price.is_finite() or not size.is_finite() or price <= 0 or size <= 0:
                        raise ValueError("trade_numeric_field_invalid_inside_gap")
                    match_id = row.get("trdMatchID")
                    if not isinstance(match_id, str) or not match_id.strip():
                        raise ValueError("trade_match_id_missing_inside_gap")
                    item = summaries[clock]
                    trade = {
                        "timestamp_ms": format(timestamp, "f"),
                        "trdMatchID": match_id,
                        "side": side,
                        "price": str(price),
                        "size": str(size),
                    }
                    item["trade_count"] += 1
                    item["side_counts"][side] += 1
                    item["total_size_by_side"][side] += size
                    item["price_min"] = price if item["price_min"] is None else min(item["price_min"], price)
                    item["price_max"] = price if item["price_max"] is None else max(item["price_max"], price)
                    if item["first_trade"] is None:
                        item["first_trade"] = trade
                    item["last_trade"] = trade
    

        except (csv.Error, UnicodeError):
            raise ValueError("trade_archive_row_invalid") from None

    for item in summaries.values():
        buy_size = item["total_size_by_side"]["Buy"]
        sell_size = item["total_size_by_side"]["Sell"]
        first_trade = item["first_trade"]
        last_trade = item["last_trade"]
        with localcontext() as context:
            context.prec = 50
            total_size = buy_size + sell_size
            net_size = buy_size - sell_size
            item["net_aggressive_size"] = format(net_size, "f")
            item["signed_size_imbalance"] = (
                format(net_size / total_size, "f") if total_size else None
            )
            if first_trade is not None and last_trade is not None:
                first_price = Decimal(first_trade["price"])
                last_price = Decimal(last_trade["price"])
                price_change = last_price - first_price
                item["first_to_last_price_change"] = format(price_change, "f")
                item["first_to_last_return_bps"] = format(
                    price_change / first_price * Decimal(10_000), "f"
                )
            else:
                item["first_to_last_price_change"] = None
                item["first_to_last_return_bps"] = None
        item["total_size_by_side"] = {
            side: str(size) for side, size in item["total_size_by_side"].items()
        }
        item["price_min"] = str(item["price_min"]) if item["price_min"] is not None else None
        item["price_max"] = str(item["price_max"]) if item["price_max"] is not None else None
    return summaries





def _first_snapshot_after_trade(
    events: list[dict[str, Any]],
    last_trade: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Return the earliest snapshot strictly later than the final in-gap trade."""
    if last_trade is None:
        return None
    last_trade_timestamp = Decimal(last_trade["timestamp_ms"])
    return next(
        (
            event for event in events
            if event.get("type") == "snapshot"
            and Decimal(event["timestamp_ms"]) > last_trade_timestamp
        ),
        None,
    )

def _first_snapshot_markout(
    snapshot: dict[str, Any] | None,
    last_trade: dict[str, Any] | None,
    net_aggressive_size: Decimal,
) -> dict[str, Any]:
    """Measure the first post-gap snapshot midpoint against the last in-gap trade."""
    if snapshot is None or last_trade is None:
        return {"status": "unavailable_no_snapshot_or_trade"}
    bids, asks = snapshot.get("best_bid"), snapshot.get("best_ask")
    if (
        snapshot.get("type") != "snapshot"
        or not isinstance(bids, list) or not bids
        or not isinstance(asks, list) or not asks
        or not isinstance(bids[0], list) or not bids[0]
        or not isinstance(asks[0], list) or not asks[0]
    ):
        return {"status": "unavailable_quote"}
    try:
        bid, ask = Decimal(bids[0][0]), Decimal(asks[0][0])
        trade_price = Decimal(last_trade["price"])
    except (InvalidOperation, TypeError, KeyError):
        return {"status": "unavailable_quote"}
    if (
        not bid.is_finite() or not ask.is_finite() or not trade_price.is_finite()
        or bid <= 0 or ask <= 0 or trade_price <= 0 or ask < bid
    ):
        return {"status": "unavailable_quote"}
    with localcontext() as context:
        context.prec = 50
        midpoint = (bid + ask) / Decimal(2)
        raw_markout = (midpoint - trade_price) / trade_price * Decimal(10_000)
        aligned_markout = (
            raw_markout if net_aggressive_size > 0
            else -raw_markout if net_aggressive_size < 0
            else None
        )
        return {
            "status": "measured",
            "snapshot_timestamp_ms": snapshot["timestamp_ms"],
            "mid_price": format(midpoint, "f"),
            "last_trade_price": format(trade_price, "f"),
            "raw_markout_bps": format(raw_markout, "f"),
            "net_flow_aligned_markout_bps": (
                format(aligned_markout, "f") if aligned_markout is not None else None
            ),
        }

def run_event_window_scan(
    date_utc: str,
    target_trade_timestamp_ms: int,
    window_ms: int = 20_000,
    timeout: float = 180.0,
) -> dict[str, Any]:
    try:
        parsed = dt.date.fromisoformat(date_utc)
    except (TypeError, ValueError) as exc:
        raise ValueError("archive_date_must_be_iso_utc_date") from exc
    if parsed.isoformat() != date_utc:
        raise ValueError("archive_date_must_be_iso_utc_date")
    if not math.isfinite(timeout) or not 0 < timeout <= 180:
        raise ValueError("timeout_out_of_range")

    trade_url, book_url = archive_urls(date_utc)
    report: dict[str, Any] = {
        "schema_version": 1,
        "symbol": SYMBOL,
        "date_utc": date_utc,
        "target_trade_timestamp_ms": _integer(target_trade_timestamp_ms),
        "window_ms_each_side": _integer(window_ms),
        "scope": "all BTCUSDT snapshot/delta messages in independent bounded clock windows, plus every BTC trade inside each observed book-event gap",
    }
    with tempfile.TemporaryDirectory(prefix="eva-bybit-event-window-") as directory:
        archive_path = Path(directory) / "orderbook.data.zip"
        trade_path = Path(directory) / "trades.csv.gz"
        report["download"] = download_archive(book_url, archive_path, timeout)
        report["trade_download"] = download_archive(trade_url, trade_path, timeout)
        report["scan"] = scan_orderbook_event_window(
            archive_path, target_trade_timestamp_ms, window_ms
        )
        intervals = {}
        for clock in ("ts", "cts"):
            events = report["scan"]["clocks"][clock]["events"]
            before = [event for event in events if event["timestamp_ms"] <= target_trade_timestamp_ms]
            after = [event for event in events if event["timestamp_ms"] > target_trade_timestamp_ms]
            if not before or not after:
                raise ValueError("book_gap_bracket_missing")
            intervals[clock] = (before[-1]["timestamp_ms"], after[0]["timestamp_ms"])
        report["book_gap_intervals_ms"] = {
            clock: {"start": bounds[0], "end": bounds[1]}
            for clock, bounds in intervals.items()
        }
        report["trade_gap_context"] = scan_trades_inside_book_gaps(trade_path, intervals)
        for clock in ("ts", "cts"):
            context = report["trade_gap_context"][clock]
            first_following_snapshot = _first_snapshot_after_trade(
                report["scan"]["clocks"][clock]["events"],
                context["last_trade"],
            )
            context["first_following_snapshot_markout"] = _first_snapshot_markout(
                first_following_snapshot,
                context["last_trade"],
                Decimal(context["net_aggressive_size"]),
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
    parser.add_argument("--window-ms", type=int, default=20_000)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.timeout > 180:
        parser.error("--timeout must be >0 and <=180 seconds")
    try:
        report = run_event_window_scan(
            args.date, args.target_trade_timestamp_ms, args.window_ms, args.timeout,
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