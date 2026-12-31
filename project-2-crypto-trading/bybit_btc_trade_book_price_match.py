"""Compare each BTC trade with the preceding reconstructed Bybit L2 book.

Historical/PAPER data-quality diagnostic only; not a fill simulator.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import io
import json
import math
import tempfile
import zipfile
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, TextIO

from bybit_btc_daily_archive_audit import BOOK_URL, DATE, SYMBOL, TRADE_URL, download_archive
from bybit_btc_orderbook_snapshot_delta_replay import _parse_side, compare_snapshot



def _reject_duplicate_json_object_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_object_key")
        result[key] = value
    return result


def _required_json_integer(value: Any) -> int:
    # JSON booleans are Python ints, and int() silently truncates floats or
    # accepts numeric strings. Bybit's ts/cts/u/seq fields are JSON integers.
    if type(value) is not int:
        raise ValueError("book_event_integer_field_required")
    return value


def _next_book_event(lines, metrics: dict[str, Any]):
    for raw_line in lines:
        if not raw_line.strip():
            continue
        try:
            message = json.loads(raw_line, object_pairs_hook=_reject_duplicate_json_object_keys)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
            metrics["parse_errors"] += 1
            continue
        if not isinstance(message, dict):
            metrics["parse_errors"] += 1
            continue
        message_type = message.get("type")
        if message_type not in ("snapshot", "delta"):
            metrics["parse_errors"] += 1
            continue
        data = message.get("data")
        if not isinstance(data, dict):
            metrics["missing_fields"] += 1
            continue
        if data.get("s") != SYMBOL:
            if data.get("s") is None:
                metrics["missing_fields"] += 1
            else:
                metrics["symbol_mismatches"] += 1
            # Never apply another symbol's or an unidentified book event to
            # the BTCUSDT replay state.
            continue
        try:
            ts = _required_json_integer(message["ts"])
            cts = _required_json_integer(message["cts"])
            update_id = _required_json_integer(data["u"])
            sequence = _required_json_integer(data["seq"])
            bids = data["b"]
            asks = data["a"]
            _parse_side(bids)
            _parse_side(asks)
        except (KeyError, TypeError, ValueError, InvalidOperation):
            metrics["missing_fields"] += 1
            continue
        return {
            "type": message_type,
            "ts": ts,
            "cts": cts,
            "u": update_id,
            "seq": sequence,
            "b": bids,
            "a": asks,
        }
    metrics["book_stream_fully_consumed"] = True
    metrics["zip_crc_checked"] = True
    return None


def _apply_book_event(event, state: dict[str, Any], metrics: dict[str, Any], depth: int):
    metrics["message_count"] += 1
    metrics["message_types"][event["type"]] += 1
    ts, cts, update_id, sequence = event["ts"], event["cts"], event["u"], event["seq"]
    is_reset_snapshot = (
        event["type"] == "snapshot"
        and state["previous_u"] is not None
        and update_id == 1
        and update_id < state["previous_u"]
    )

    # A delta before the first snapshot is rejected, not applied. Do not let
    # its timestamps or sequence values alter the replay timeline.
    if event["type"] == "delta":
        metrics["delta_count"] += 1
        if not state["initialized"]:
            metrics["parse_errors"] += 1
            return
    message_bids = _parse_side(event["b"])
    message_asks = _parse_side(event["a"])
    event_summary = {
        "type": event["type"],
        "ts": ts,
        "cts": cts,
        "update_id": update_id,
        "sequence": sequence,
        "update_id_delta": (
            update_id - state["previous_u"] if state["previous_u"] is not None else None
        ),
        "sequence_delta": (
            sequence - state["previous_seq"] if state["previous_seq"] is not None else None
        ),
        "cts_delta_ms": (
            cts - state["previous_cts"] if state["previous_cts"] is not None else None
        ),
        "bid_update_count": len(event["b"]),
        "ask_update_count": len(event["a"]),
    }
    snapshot_gap_detected = False

    if state["previous_ts"] is not None and ts < state["previous_ts"]:
        metrics["timestamp_regressions"] += 1
    if state["previous_cts"] is not None and cts < state["previous_cts"]:
        metrics["cts_regressions"] += 1
    if state["previous_u"] is not None and update_id < state["previous_u"]:
        if event["type"] == "snapshot" and update_id == 1:
            metrics["reset_snapshots"] += 1
        else:
            metrics["update_id_regressions"] += 1
    elif state["previous_u"] is not None and event["type"] == "delta" and update_id > state["previous_u"] + 1:
        metrics["update_id_gap_events"] += 1
        metrics["update_ids_skipped"] += update_id - state["previous_u"] - 1
    elif (
        state["previous_u"] is not None
        and event["type"] == "snapshot"
        and not is_reset_snapshot
        and update_id > state["previous_u"] + 1
    ):
        # A non-reset snapshot can jump over update IDs after a stream interruption.
        # Record this separately from delta gaps; keep snapshot comparisons fail-closed.
        metrics["snapshot_update_id_gap_events"] += 1
        metrics["snapshot_update_ids_skipped"] += update_id - state["previous_u"] - 1
        snapshot_gap_detected = True
    if state["previous_seq"] is not None and sequence < state["previous_seq"]:
        metrics["sequence_regressions"] += 1
    previous_event = {
        "type": state["previous_type"],
        "ts": state["previous_ts"],
        "cts": state["previous_cts"],
        "update_id": state["previous_u"],
        "sequence": state["previous_seq"],
    }
    if event["type"] == "snapshot" and state["initialized"]:
        metrics["snapshot_replacement_count"] += 1
        metrics["snapshot_replacement_boundaries"].append({
            "previous_event": previous_event,
            "snapshot_event": {
                "type": event["type"], "ts": ts, "cts": cts,
                "update_id": update_id, "sequence": sequence,
            },
        })
    state["previous_type"] = event["type"]
    state["previous_ts"], state["previous_cts"] = ts, cts
    state["previous_u"], state["previous_seq"] = update_id, sequence
    if state["first_ts"] is None:
        state["first_ts"], state["first_cts"] = ts, cts
    state["last_ts"], state["last_cts"] = ts, cts

    if event["type"] == "snapshot":
        metrics["snapshot_count"] += 1
        metrics["snapshot_depths"].append({
            "bid_levels": len(message_bids),
            "ask_levels": len(message_asks),
            "ts": ts,
            "cts": cts,
            "update_id": update_id,
        })
        if state["initialized"]:
            if is_reset_snapshot:
                # A new update-ID epoch is not comparable with the prior epoch's
                # replay state. Record the boundary, then establish the new
                # snapshot as the baseline. Non-reset snapshots remain strict.
                metrics["snapshot_comparison_skips"].append({
                    "reason": "update_id_reset_boundary",
                    "snapshot_event": {
                        "type": event["type"],
                        "ts": ts,
                        "cts": cts,
                        "update_id": update_id,
                        "sequence": sequence,
                    },
                    "previous_event": previous_event,
                })
            else:
                comparison = compare_snapshot(
                    state["bids"], state["asks"], message_bids, message_asks, depth
                )
                comparison["snapshot_event"] = {
                    "type": event["type"],
                    "ts": ts,
                    "cts": cts,
                    "update_id": update_id,
                    "sequence": sequence,
                }
                comparison["previous_event"] = previous_event
                metrics["snapshot_comparisons"].append(comparison)
        state["bids"], state["asks"] = message_bids, message_asks
        state["initialized"] = True
    else:
        metrics["delta_price_updates"] += len(event["b"]) + len(event["a"])
        for price_raw, size_raw in event["b"]:
            price, size = Decimal(str(price_raw)), Decimal(str(size_raw))
            if size == 0:
                metrics["zero_size_deletions"] += 1
                if state["bids"].pop(price, None) is None:
                    metrics["deletion_misses"] += 1
            else:
                state["bids"][price] = size
        for price_raw, size_raw in event["a"]:
            price, size = Decimal(str(price_raw)), Decimal(str(size_raw))
            if size == 0:
                metrics["zero_size_deletions"] += 1
                if state["asks"].pop(price, None) is None:
                    metrics["deletion_misses"] += 1
            else:
                state["asks"][price] = size
    # Publish timestamps only after the event has actually been applied.
    if metrics["first_ts"] is None:
        metrics["first_ts"] = ts
        metrics["first_cts"] = cts
    metrics["last_ts"] = ts
    metrics["last_cts"] = cts
    metrics["max_book_bid_levels"] = max(metrics["max_book_bid_levels"], len(state["bids"]))
    metrics["max_book_ask_levels"] = max(metrics["max_book_ask_levels"], len(state["asks"]))

    # Keep only a small metadata window around each non-reset snapshot gap.
    # This is forensic context, not a continuity waiver or a retained raw archive.
    for context in metrics["snapshot_update_id_gap_contexts"]:
        if len(context["following_events"]) < 5:
            context["following_events"].append(event_summary)
    if snapshot_gap_detected:
        metrics["snapshot_update_id_gap_contexts"].append({
            "previous_events": list(state["recent_event_summaries"]),
            "snapshot_event": event_summary,
            "following_events": [],
        })
        metrics["snapshot_update_id_gap_contexts"] = (
            metrics["snapshot_update_id_gap_contexts"][-20:]
        )
    state["recent_event_summaries"].append(event_summary)
    state["recent_event_summaries"] = state["recent_event_summaries"][-5:]


FRESHNESS_WINDOWS_MS = (10, 50, 100, 250, 500, 1000)


def _side_metrics():
    return {
        "trades": 0,
        "price_in_opposite_book": 0,
        "price_at_best_opposite": 0,
        "price_at_or_beyond_best_opposite": 0,
        "no_opposite_book": 0,
        "quote_age_ms_sum": 0,
        "quote_age_ms_max": None,
        "freshness": {
            str(window): {
                "trades": 0,
                "price_in_opposite_book": 0,
                "price_at_best_opposite": 0,
                "price_at_or_beyond_best_opposite": 0,
            }
            for window in FRESHNESS_WINDOWS_MS
        },
    }


def _percent(value: int, total: int) -> float | None:
    return round(100.0 * value / total, 4) if total else None


def match_trade_book_streams(
    trade_stream: TextIO, book_lines, depth: int = 200
) -> dict[str, Any]:
    book_metrics: dict[str, Any] = {
        "message_count": 0,
        "message_types": Counter(),
        "parse_errors": 0,
        "missing_fields": 0,
        "symbol_mismatches": 0,
        "timestamp_regressions": 0,
        "cts_regressions": 0,
        "update_id_regressions": 0,
        "update_id_gap_events": 0,
        "update_ids_skipped": 0,
        "snapshot_update_id_gap_events": 0,
        "snapshot_update_ids_skipped": 0,
        "snapshot_update_id_gap_contexts": [],
        "sequence_regressions": 0,
        "reset_snapshots": 0,
        "snapshot_count": 0,
        "delta_count": 0,
        "snapshot_depths": [],
        "snapshot_comparisons": [],
        "snapshot_comparison_skips": [],
        "snapshot_replacement_count": 0,
        "snapshot_replacement_boundaries": [],
        "delta_price_updates": 0,
        "zero_size_deletions": 0,
        "deletion_misses": 0,
        "max_book_bid_levels": 0,
        "max_book_ask_levels": 0,
        "first_ts": None,
        "last_ts": None,
        "first_cts": None,
        "last_cts": None,
        "book_stream_fully_consumed": False,
        "zip_crc_checked": False,
    }
    state = {
        "bids": {}, "asks": {}, "initialized": False,
        "previous_type": None, "previous_ts": None, "previous_cts": None,
        "previous_u": None, "previous_seq": None,
        "recent_event_summaries": [],
        "first_ts": None, "last_ts": None,
        "first_cts": None, "last_cts": None,
    }
    book_line_iterator = iter(book_lines)
    next_event = _next_book_event(book_line_iterator, book_metrics)
    reader = csv.DictReader(trade_stream, strict=True)
    required = {"timestamp", "symbol", "side", "size", "price", "trdMatchID"}
    header_parse_error = False
    try:
        # DictReader parses the header lazily when fieldnames is first accessed.
        # Keep that boundary inside the same fail-closed contract as data rows.
        header = reader.fieldnames or []
    except csv.Error:
        header = []
        header_parse_error = True
    missing_columns = sorted(required - set(header))
    duplicate_columns = sorted(
        name for name, count in Counter(header).items() if count > 1
    )
    trade_metrics: dict[str, Any] = {
        "header": header,
        "missing_columns": missing_columns,
        "duplicate_columns": duplicate_columns,
        "row_count": 0,
        "invalid_rows": 0,
        "csv_parse_errors": int(header_parse_error),
        "header_parse_errors": int(header_parse_error),
        "trade_stream_fully_consumed": False,
        "gzip_crc_checked": False,
        "symbol_mismatches": 0,
        "timestamp_regressions": 0,
        "trades_before_first_book": 0,
        "trades_before_snapshot_replacement": 0,
        "trades_with_preceding_book": 0,
        "first_timestamp": None,
        "last_timestamp": None,
        "taker_side_counts": Counter(),
        "rpi_value_counts": Counter(),
        "by_side": {"Buy": _side_metrics(), "Sell": _side_metrics()},
    }
    if header_parse_error or missing_columns or duplicate_columns:
        trade_metrics["schema_ok"] = False
        return {"trade": trade_metrics, "book": book_metrics, "overall_status": "REVIEW_REQUIRED"}
    trade_metrics["schema_ok"] = True
    previous_trade_timestamp = None

    def _iter_trade_rows():
        try:
            yield from reader
        except csv.Error:
            # A malformed CSV record is an invalid row, not a successful partial audit.
            trade_metrics["row_count"] += 1
            trade_metrics["invalid_rows"] += 1
            trade_metrics["csv_parse_errors"] += 1

    for row in _iter_trade_rows():
        trade_metrics["row_count"] += 1
        # DictReader uses None for surplus cells and missing trailing fields.
        if None in row or any(value is None for value in row.values()):
            trade_metrics["invalid_rows"] += 1
            continue
        # trdMatchID is a required trade identifier, not an optional annotation.
        if not row["trdMatchID"].strip():
            trade_metrics["invalid_rows"] += 1
            continue
        try:
            timestamp = Decimal(row["timestamp"])
            price = Decimal(row["price"])
            size = Decimal(row["size"])
            side = row["side"]
            if not timestamp.is_finite() or not price.is_finite() or not size.is_finite():
                raise ValueError("non_finite_trade_field")
            if timestamp <= 0 or price <= 0 or size <= 0 or side not in ("Buy", "Sell"):
                raise ValueError("invalid_trade_field")
        except (KeyError, InvalidOperation, ValueError):
            trade_metrics["invalid_rows"] += 1
            continue
        if row["symbol"] != SYMBOL:
            trade_metrics["symbol_mismatches"] += 1
            # This audit describes BTCUSDT trades only. Keep the row-level
            # mismatch visible, but never let a foreign symbol affect BTC
            # timestamps, side counts, or book-price observations.
            continue
        if previous_trade_timestamp is not None and timestamp < previous_trade_timestamp:
            trade_metrics["timestamp_regressions"] += 1
        if trade_metrics["first_timestamp"] is None:
            trade_metrics["first_timestamp"] = str(timestamp)
        trade_metrics["last_timestamp"] = str(timestamp)
        previous_trade_timestamp = timestamp
        trade_metrics["taker_side_counts"][side] += 1
        if "RPI" in row and row["RPI"] is not None:
            trade_metrics["rpi_value_counts"][row["RPI"].strip().lower()] += 1

        trade_ms = int(timestamp * Decimal(1000))
        while next_event is not None and next_event["cts"] <= trade_ms:
            _apply_book_event(next_event, state, book_metrics, depth)
            next_event = _next_book_event(book_line_iterator, book_metrics)

        if not state["initialized"]:
            trade_metrics["trades_before_first_book"] += 1
            continue

        # A later snapshot is an authoritative replacement. Trades after the
        # last applied event but before that snapshot have no proven preceding
        # book in this replay and must not enter the price/book sample.
        if (
            next_event is not None
            and next_event["type"] == "snapshot"
            and state["previous_cts"] is not None
            and state["previous_cts"] < trade_ms < next_event["cts"]
        ):
            trade_metrics["trades_before_snapshot_replacement"] += 1
            continue

        trade_metrics["trades_with_preceding_book"] += 1
        side_report = trade_metrics["by_side"][side]
        side_report["trades"] += 1
        # Quote age is measured against the latest applied book event's cts,
        # using the same clock that selects the preceding book state.
        quote_age_ms = trade_ms - state["previous_cts"]
        side_report["quote_age_ms_sum"] += quote_age_ms
        if side_report["quote_age_ms_max"] is None or quote_age_ms > side_report["quote_age_ms_max"]:
            side_report["quote_age_ms_max"] = quote_age_ms
        opposite = state["asks"] if side == "Buy" else state["bids"]
        price_present = price in opposite if opposite else False
        best_opposite = (min(opposite) if side == "Buy" else max(opposite)) if opposite else None
        at_best = bool(opposite) and price == best_opposite
        at_or_beyond_best = bool(opposite) and (
            (side == "Buy" and price >= best_opposite) or
            (side == "Sell" and price <= best_opposite)
        )
        if not opposite:
            side_report["no_opposite_book"] += 1
        else:
            if price_present:
                side_report["price_in_opposite_book"] += 1
            if at_best:
                side_report["price_at_best_opposite"] += 1
            if at_or_beyond_best:
                side_report["price_at_or_beyond_best_opposite"] += 1

        for window_ms in FRESHNESS_WINDOWS_MS:
            if quote_age_ms <= window_ms:
                window = side_report["freshness"][str(window_ms)]
                window["trades"] += 1
                if price_present:
                    window["price_in_opposite_book"] += 1
                if at_best:
                    window["price_at_best_opposite"] += 1
                if at_or_beyond_best:
                    window["price_at_or_beyond_best_opposite"] += 1

    # The gzip CRC is checked only when the text reader reaches actual EOF.
    # A caught csv.Error terminates the DictReader early, so do not claim CRC validation.
    trade_metrics["trade_stream_fully_consumed"] = trade_metrics["csv_parse_errors"] == 0
    trade_metrics["gzip_crc_checked"] = trade_metrics["trade_stream_fully_consumed"]

    # Consume the rest of the book stream, including the end-of-day full snapshot.
    while next_event is not None:
        _apply_book_event(next_event, state, book_metrics, depth)
        next_event = _next_book_event(book_line_iterator, book_metrics)

    for side, values in trade_metrics["by_side"].items():
        total = values["trades"]
        values["price_in_opposite_book_pct"] = _percent(values["price_in_opposite_book"], total)
        values["price_at_best_opposite_pct"] = _percent(values["price_at_best_opposite"], total)
        values["price_at_or_beyond_best_opposite_pct"] = _percent(
            values["price_at_or_beyond_best_opposite"], total
        )

    all_snapshot_comparisons_match = (
        bool(book_metrics["snapshot_comparisons"])
        and all(item["matches"] for item in book_metrics["snapshot_comparisons"])
    )
    book_metrics["all_snapshot_comparisons_match"] = all_snapshot_comparisons_match
    book_metrics["final_snapshot_matches"] = (
        bool(book_metrics["snapshot_comparisons"])
        and book_metrics["snapshot_comparisons"][-1]["matches"]
    )
    trade_ok = (
        trade_metrics["schema_ok"]
        and trade_metrics["row_count"] > 0
        and trade_metrics["invalid_rows"] == 0
        and trade_metrics["symbol_mismatches"] == 0
        and trade_metrics["timestamp_regressions"] == 0
        and trade_metrics["trades_with_preceding_book"] > 0
    )
    book_ok = (
        book_metrics["message_count"] > 0
        and book_metrics["parse_errors"] == 0
        and book_metrics["missing_fields"] == 0
        and book_metrics["symbol_mismatches"] == 0
        and book_metrics["timestamp_regressions"] == 0
        and book_metrics["cts_regressions"] == 0
        and book_metrics["update_id_regressions"] == 0
        and book_metrics["update_id_gap_events"] == 0
        and book_metrics["snapshot_update_id_gap_events"] == 0
        and book_metrics["sequence_regressions"] == 0
        and book_metrics["deletion_misses"] == 0
        and book_metrics["snapshot_count"] >= 2
        and trade_metrics["trades_before_snapshot_replacement"] == 0
        and book_metrics["delta_count"] > 0
        and all_snapshot_comparisons_match
        and all(
            item["bid_levels"] == depth and item["ask_levels"] == depth
            for item in book_metrics["snapshot_depths"]
        )
    )
    return {
        "trade": trade_metrics,
        "book": book_metrics,
        "trade_checks_passed": bool(trade_ok),
        "book_checks_passed": bool(book_ok),
        "overall_status": "TRADE_BOOK_MATCH_AUDIT_OK" if trade_ok and book_ok else "REVIEW_REQUIRED",
        "interpretation": (
            "Descriptive price/side presence against the preceding cts book only; "
            "not a fill, queue, latency or profitability simulation."
        ),
    }


def run_audit(timeout: float = 180.0) -> dict[str, Any]:
    report: dict[str, Any] = {
        "schema_version": 1,
        "date_utc": DATE,
        "symbol": SYMBOL,
        "clock": "cts",
        "depth": 200,
        "scope": "trade price/side presence against preceding reconstructed L2 state",
        "overall_status": "REVIEW_REQUIRED",
    }
    with tempfile.TemporaryDirectory(prefix="eva-bybit-btc-trade-book-match-") as directory:
        root = Path(directory)
        trade_path = root / "trades.csv.gz"
        book_path = root / "orderbook.data.zip"
        try:
            report["book_download"] = download_archive(BOOK_URL, book_path, timeout)
            report["trade_download"] = download_archive(TRADE_URL, trade_path, timeout)
            with zipfile.ZipFile(book_path, "r") as archive:
                members = [item for item in archive.infolist() if not item.is_dir()]
                if len(members) != 1:
                    raise ValueError(f"expected_one_orderbook_member_found_{len(members)}")
                with archive.open(members[0], "r") as raw:
                    with io.TextIOWrapper(raw, encoding="utf-8") as book_stream:
                        with gzip.open(trade_path, "rt", encoding="utf-8", newline="") as trade_stream:
                            report["audit"] = match_trade_book_streams(
                                trade_stream, book_stream, depth=200
                            )
            report["orderbook_member"] = members[0].filename
            report["gzip_crc_checked"] = report["audit"]["trade"].get("gzip_crc_checked") is True
            report["zip_crc_checked"] = report["audit"]["book"].get("zip_crc_checked") is True
        except Exception as exc:
            report["error"] = f"{type(exc).__name__}:{exc}"
    if "audit" in report:
        report["overall_status"] = report["audit"]["overall_status"]
        report["retained_archive_bytes"] = 0
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.timeout > 300:
        parser.error("--timeout must be >0 and <=300 seconds")
    report = run_audit(args.timeout)
    report["checked_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(rendered)
    print(rendered, end="")
    return 0 if report["overall_status"] == "TRADE_BOOK_MATCH_AUDIT_OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
