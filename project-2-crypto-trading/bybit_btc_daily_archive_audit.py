"""Download and stream-audit one day of public Bybit BTCUSDT archives.

Historical data-quality only. No authentication, trading, or retained raw data.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import math
import tempfile
import urllib.request
import zipfile
from array import array
from collections import Counter, deque
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, TextIO
from eva_bybit_book_replay_guard_v7 import BookSyncError, BybitIdentityBoundBook


DATE = "2026-12-20"
SYMBOL = "BTCUSDT"
SUPPORTED_SYMBOLS = frozenset({"BTCUSDT", "SOLUSDT"})

def archive_urls(date_utc: str = DATE, symbol: str = SYMBOL) -> tuple[str, str]:
    try:
        parsed = dt.date.fromisoformat(date_utc)
    except (TypeError, ValueError) as exc:
        raise ValueError("archive_date_must_be_iso_utc_date") from exc
    if parsed.isoformat() != date_utc:
        raise ValueError("archive_date_must_be_iso_utc_date")
    if symbol not in SUPPORTED_SYMBOLS:
        raise ValueError("unsupported_bybit_linear_symbol")
    return (
        f"https://public.bybit.com/trading/{symbol}/{symbol}{date_utc}.csv.gz",
        f"https://quote-saver.bycsi.com/orderbook/linear/{symbol}/{date_utc}_{symbol}_ob200.data.zip",
    )


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject ambiguous JSON objects at every nesting depth."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def _reject_nonstandard_json_constant(value: str) -> None:
    """Reject NaN and Infinity tokens, which are not valid JSON constants."""
    raise ValueError("nonstandard_json_constant")


def _required_json_integer(value: Any) -> int:
    # bool is an int subclass; JSON schema fields here must be actual integers.
    if type(value) is not int:
        raise ValueError("book_event_integer_field_required")
    return value


def _decimal(value: Any) -> Decimal:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("numeric_field_missing")
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("numeric_field_invalid") from exc
    if not number.is_finite():
        raise ValueError("numeric_field_non_finite")
    return number


def download_archive(url: str, destination: Path, timeout: float = 60.0) -> dict[str, Any]:
    request = urllib.request.Request(
        url, headers={"User-Agent": "EVA-PAPER-historical-audit/1.0"}
    )
    digest = hashlib.sha256()
    byte_count = 0
    with urllib.request.urlopen(request, timeout=timeout) as response:
        expected_length = response.headers.get("Content-Length")
        with destination.open("xb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                digest.update(chunk)
                byte_count += len(chunk)
        if expected_length and expected_length.isdigit() and byte_count != int(expected_length):
            raise IOError("download_length_mismatch")
        return {
            "url": url,
            "downloaded_bytes": byte_count,
            "content_length": int(expected_length) if expected_length and expected_length.isdigit() else None,
            "sha256": digest.hexdigest(),
            "last_modified": response.headers.get("Last-Modified"),
        }


def _hist_percentile(histogram: Counter[int], count: int, quantile: float) -> int | None:
    if count <= 0:
        return None
    target = max(1, math.ceil(count * quantile))
    cumulative = 0
    for value, frequency in sorted(histogram.items()):
        cumulative += frequency
        if cumulative >= target:
            return value
    return None


def audit_trade_stream(
    stream: TextIO,
    symbol: str = SYMBOL,
    book_ts_values: array | None = None,
    book_cts_values: array | None = None,
) -> dict[str, Any]:
    reader = csv.DictReader(stream)
    header = reader.fieldnames or []
    required = {"timestamp", "symbol", "side", "size", "price", "trdMatchID"}
    missing = sorted(required - set(header))
    if missing:
        return {
            "schema_ok": False, "header": header, "missing_columns": missing,
            "row_count": 0, "error": "required_trade_columns_missing",
        }

    row_count = 0
    invalid_rows = 0
    symbol_mismatches = 0
    timestamp_regressions = 0
    side_counts: Counter[str] = Counter()
    rpi_counts: Counter[str] = Counter()
    first_timestamp = None
    last_timestamp = None
    previous_timestamp = None
    clock_states: dict[str, dict[str, Any]] = {}
    if book_ts_values is not None and book_cts_values is not None:
        clock_states = {
            "ts": {
                "values": book_ts_values, "index": 0, "last": None,
                "before_first": 0, "count": 0, "sum_age": 0, "max_age": -1,
                "max_trade_timestamp_ms": None,
                "max_preceding_book_timestamp_ms": None,
                "max_trade_match_id": None,
                "histogram": Counter(),
            },
            "cts": {
                "values": book_cts_values, "index": 0, "last": None,
                "before_first": 0, "count": 0, "sum_age": 0, "max_age": -1,
                "max_trade_timestamp_ms": None,
                "max_preceding_book_timestamp_ms": None,
                "max_trade_match_id": None,
                "histogram": Counter(),
            },
        }

    for row in reader:
        row_count += 1
        try:
            timestamp = _decimal(row["timestamp"])
            price = _decimal(row["price"])
            size = _decimal(row["size"])
            if timestamp <= 0 or price <= 0 or size <= 0:
                raise ValueError("non_positive_trade_field")
            side = row["side"]
            if side not in ("Buy", "Sell"):
                raise ValueError("invalid_taker_side")
            if row["symbol"] != symbol:
                symbol_mismatches += 1
                # Preserve the mismatch count, but never let another or
                # unidentified market affect BTC time, side, RPI, or clock metrics.
                continue
            if previous_timestamp is not None and timestamp < previous_timestamp:
                timestamp_regressions += 1
            if first_timestamp is None:
                first_timestamp = str(timestamp)
            last_timestamp = str(timestamp)
            previous_timestamp = timestamp
            side_counts[side] += 1
            if "RPI" in row and row["RPI"] is not None:
                rpi_counts[row["RPI"].strip().lower()] += 1

            if clock_states:
                trade_ms = int(timestamp * Decimal(1000))
                for state in clock_states.values():
                    values = state["values"]
                    while state["index"] < len(values) and values[state["index"]] <= trade_ms:
                        state["last"] = values[state["index"]]
                        state["index"] += 1
                    if state["last"] is None:
                        state["before_first"] += 1
                    else:
                        age = trade_ms - state["last"]
                        state["count"] += 1
                        state["sum_age"] += age
                        if age > state["max_age"]:
                            state["max_age"] = age
                            state["max_trade_timestamp_ms"] = trade_ms
                            state["max_preceding_book_timestamp_ms"] = state["last"]
                            state["max_trade_match_id"] = row.get("trdMatchID")
                        state["histogram"][age] += 1
        except (KeyError, ValueError, InvalidOperation):
            invalid_rows += 1

    report = {
        "schema_ok": True,
        "header": header,
        "row_count": row_count,
        "invalid_rows": invalid_rows,
        "symbol_mismatches": symbol_mismatches,
        "timestamp_regressions": timestamp_regressions,
        "first_timestamp": first_timestamp,
        "last_timestamp": last_timestamp,
        "taker_side_counts": dict(side_counts),
        "rpi_column_present": "RPI" in header,
        "rpi_value_counts": dict(rpi_counts),
        "gzip_crc_checked": True,
    }
    if clock_states:
        alignment = {}
        for name, state in clock_states.items():
            count = state["count"]
            alignment[name] = {
                "matched_trades": count,
                "trades_before_first_book_message": state["before_first"],
                "p50_preceding_message_age_ms": _hist_percentile(state["histogram"], count, 0.50),
                "p95_preceding_message_age_ms": _hist_percentile(state["histogram"], count, 0.95),
                "p99_preceding_message_age_ms": _hist_percentile(state["histogram"], count, 0.99),
                "mean_preceding_message_age_ms": (
                    round(state["sum_age"] / count, 3) if count else None
                ),
                "max_preceding_message_age_ms": state["max_age"] if count else None,
                "max_age_trade_timestamp_ms": state["max_trade_timestamp_ms"],
                "max_age_preceding_book_timestamp_ms": state["max_preceding_book_timestamp_ms"],
                "max_age_trade_match_id": state["max_trade_match_id"],
            }
        report["clock_alignment"] = alignment
        report["clock_alignment_valid"] = timestamp_regressions == 0
    return report


def audit_orderbook_lines(
    lines, symbol: str = SYMBOL, collect_clocks: bool = False,
    collect_quotes: bool = False,
) -> dict[str, Any]:
    message_count = 0
    parse_errors = 0
    symbol_mismatches = 0
    missing_fields = 0
    timestamp_regressions = 0
    cts_regressions = 0
    update_id_regressions = 0
    sequence_regressions = 0
    reset_snapshots = 0
    message_types: Counter[str] = Counter()
    first_timestamp = None
    last_timestamp = None
    previous_timestamp = None
    first_cts = None
    last_cts = None
    previous_cts = None
    previous_update_id = None
    previous_sequence = None
    first_top_keys = None
    first_data_keys = None
    max_bid_entries = 0
    max_ask_entries = 0
    max_snapshot_bid_entries = 0
    max_snapshot_ask_entries = 0
    max_delta_bid_entries = 0
    max_delta_ask_entries = 0
    snapshot_depths = []
    ts_values = array("Q")
    cts_values = array("Q")
    best_bid_values = array("d")
    best_ask_values = array("d")
    best_bid_size_values = array("d")
    best_ask_size_values = array("d")
    replay_book = BybitIdentityBoundBook(symbol=symbol, depth=200, max_levels=200)
    replay_applied = 0
    replay_errors = 0
    replay_first_error = None

    for raw_line in lines:
        if not raw_line.strip():
            continue
        try:
            message = json.loads(
                raw_line,
                object_pairs_hook=_reject_duplicate_json_keys,
                parse_constant=_reject_nonstandard_json_constant,
            )
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
            parse_errors += 1
            continue
        if not isinstance(message, dict):
            parse_errors += 1
            continue
        message_count += 1
        if first_top_keys is None:
            first_top_keys = sorted(message.keys())
        message_type = message.get("type")
        message_types[str(message_type)] += 1
        if message_type not in ("snapshot", "delta"):
            missing_fields += 1
            # Unknown message types are not valid BTC book observations.
            continue
        data = message.get("data")
        if not isinstance(data, dict):
            missing_fields += 1
            continue
        if first_data_keys is None:
            first_data_keys = sorted(data.keys())
        message_symbol = data.get("s")
        if message_symbol is None:
            missing_fields += 1
            # An unidentified event cannot contribute to this symbol's clocks.
            continue
        elif message_symbol != symbol:
            symbol_mismatches += 1
            # Keep the mismatch visible, but exclude foreign-market events
            # from BTC timestamps, sequence checks, depth metrics, and clocks.
            continue

        # Validate the entire event before publishing any BTC-specific metric.
        # Partial TS/CTS arrays would no longer describe the same event sequence.
        try:
            timestamp = _required_json_integer(message.get("ts", data.get("ts")))
            cts = _required_json_integer(message.get("cts"))
            update_id = _required_json_integer(data.get("u"))
            sequence = _required_json_integer(data.get("seq"))
            bids = data.get("b")
            asks = data.get("a")
            if not isinstance(bids, list) or not isinstance(asks, list):
                raise ValueError("book_event_sides_must_be_lists")
        except (TypeError, ValueError):
            missing_fields += 1
            continue

        if previous_timestamp is not None and timestamp < previous_timestamp:
            timestamp_regressions += 1
        if first_timestamp is None:
            first_timestamp = timestamp
        last_timestamp = timestamp
        previous_timestamp = timestamp
        if collect_clocks:
            ts_values.append(timestamp)

        if previous_cts is not None and cts < previous_cts:
            cts_regressions += 1
        if first_cts is None:
            first_cts = cts
        last_cts = cts
        previous_cts = cts
        if collect_clocks:
            cts_values.append(cts)

        if previous_update_id is not None and update_id < previous_update_id:
            if message_type == "snapshot" and update_id == 1:
                reset_snapshots += 1
            else:
                update_id_regressions += 1
        previous_update_id = update_id

        if previous_sequence is not None and sequence < previous_sequence:
            sequence_regressions += 1
        previous_sequence = sequence

        max_bid_entries = max(max_bid_entries, len(bids))
        max_ask_entries = max(max_ask_entries, len(asks))
        if message_type == "snapshot":
            max_snapshot_bid_entries = max(max_snapshot_bid_entries, len(bids))
            max_snapshot_ask_entries = max(max_snapshot_ask_entries, len(asks))
            snapshot_depths.append({"bid_entries": len(bids), "ask_entries": len(asks)})
        else:
            max_delta_bid_entries = max(max_delta_bid_entries, len(bids))
            max_delta_ask_entries = max(max_delta_ask_entries, len(asks))

        try:
            replay_book.apply(message)
            replay_applied += 1
            if collect_quotes:
                state = replay_book.state()
                best_bid_values.append(state.bids[0][0])
                best_bid_size_values.append(state.bids[0][1])
                best_ask_values.append(state.asks[0][0])
                best_ask_size_values.append(state.asks[0][1])
        except (BookSyncError, KeyError, TypeError, ValueError) as exc:
            replay_errors += 1
            if replay_first_error is None:
                replay_first_error = {
                    "message_index": message_count,
                    "error": f"{type(exc).__name__}:{exc}",
                }

    report = {
        "message_count": message_count,
        "parse_errors": parse_errors,
        "symbol_mismatches": symbol_mismatches,
        "missing_fields": missing_fields,
        "timestamp_regressions": timestamp_regressions,
        "cts_regressions": cts_regressions,
        "update_id_regressions": update_id_regressions,
        "sequence_regressions": sequence_regressions,
        "reset_snapshots": reset_snapshots,
        "message_types": dict(message_types),
        "first_timestamp": first_timestamp,
        "last_timestamp": last_timestamp,
        "first_cts": first_cts,
        "last_cts": last_cts,
        "first_top_level_keys": first_top_keys,
        "first_data_keys": first_data_keys,
        "max_bid_entries_per_message": max_bid_entries,
        "max_ask_entries_per_message": max_ask_entries,
        "max_snapshot_bid_entries": max_snapshot_bid_entries,
        "max_snapshot_ask_entries": max_snapshot_ask_entries,
        "max_delta_bid_entries": max_delta_bid_entries,
        "max_delta_ask_entries": max_delta_ask_entries,
        "snapshot_depths": snapshot_depths,
    }
    replay_final = None
    if replay_book.synced:
        state = replay_book.state()
        best_bid = state.bids[0]
        best_ask = state.asks[0]
        replay_final = {
            "update_id": state.update_id,
            "sequence": state.seq,
            "ts_ms": state.ts_ms,
            "cts_ms": state.cts_ms,
            "best_bid": [str(best_bid[0]), str(best_bid[1])],
            "best_ask": [str(best_ask[0]), str(best_ask[1])],
            "bid_levels": len(state.bids),
            "ask_levels": len(state.asks),
        }
    report.update({
        "book_replay_applied": replay_applied,
        "book_replay_errors": replay_errors,
        "book_replay_synced": replay_book.synced,
        "book_replay_first_error": replay_first_error,
        "book_replay_final": replay_final,
    })
    if collect_clocks:
        report["_clock_ts_values"] = ts_values
        report["_clock_cts_values"] = cts_values
    if collect_quotes:
        report["_best_bid_values"] = best_bid_values
        report["_best_ask_values"] = best_ask_values
        report["_best_bid_size_values"] = best_bid_size_values
        report["_best_ask_size_values"] = best_ask_size_values
    return report


def audit_trade_archive(
    path: Path,
    symbol: str = SYMBOL,
    book_ts_values: array | None = None,
    book_cts_values: array | None = None,
) -> dict[str, Any]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        return audit_trade_stream(stream, symbol, book_ts_values, book_cts_values)


def audit_orderbook_archive(
    path: Path, symbol: str = SYMBOL, collect_quotes: bool = False
) -> dict[str, Any]:
    with zipfile.ZipFile(path, "r") as archive:
        members = [item for item in archive.infolist() if not item.is_dir()]
        if not members:
            raise ValueError("orderbook_zip_has_no_data_member")
        reports = []
        for member in members:
            with archive.open(member, "r") as raw:
                import io
                with io.TextIOWrapper(raw, encoding="utf-8") as stream:
                    reports.append(audit_orderbook_lines(
                        stream, symbol, collect_clocks=True, collect_quotes=collect_quotes
                    ))
        aggregate = {
            "member_names": [item.filename for item in members],
            "member_count": len(members),
            "message_count": sum(item["message_count"] for item in reports),
            "parse_errors": sum(item["parse_errors"] for item in reports),
            "symbol_mismatches": sum(item["symbol_mismatches"] for item in reports),
            "missing_fields": sum(item["missing_fields"] for item in reports),
            "timestamp_regressions": sum(item["timestamp_regressions"] for item in reports),
            "cts_regressions": sum(item["cts_regressions"] for item in reports),
            "update_id_regressions": sum(item["update_id_regressions"] for item in reports),
            "sequence_regressions": sum(item["sequence_regressions"] for item in reports),
            "reset_snapshots": sum(item["reset_snapshots"] for item in reports),
            "message_types": dict(sum((Counter(item["message_types"]) for item in reports), Counter())),
            "first_timestamp": next((item["first_timestamp"] for item in reports if item["first_timestamp"] is not None), None),
            "last_timestamp": next((item["last_timestamp"] for item in reversed(reports) if item["last_timestamp"] is not None), None),
            "first_cts": next((item["first_cts"] for item in reports if item["first_cts"] is not None), None),
            "last_cts": next((item["last_cts"] for item in reversed(reports) if item["last_cts"] is not None), None),
            "first_top_level_keys": next((item["first_top_level_keys"] for item in reports if item["first_top_level_keys"]), None),
            "first_data_keys": next((item["first_data_keys"] for item in reports if item["first_data_keys"]), None),
            "max_bid_entries_per_message": max((item["max_bid_entries_per_message"] for item in reports), default=0),
            "max_ask_entries_per_message": max((item["max_ask_entries_per_message"] for item in reports), default=0),
            "max_snapshot_bid_entries": max((item["max_snapshot_bid_entries"] for item in reports), default=0),
            "max_snapshot_ask_entries": max((item["max_snapshot_ask_entries"] for item in reports), default=0),
            "max_delta_bid_entries": max((item["max_delta_bid_entries"] for item in reports), default=0),
            "max_delta_ask_entries": max((item["max_delta_ask_entries"] for item in reports), default=0),
            "snapshot_depths": [depth for item in reports for depth in item["snapshot_depths"]],
            # Preserve strict replay outcomes when combining archive members;
            # otherwise the final gate sees missing fields and cannot prove sync.
            "book_replay_applied": sum(item["book_replay_applied"] for item in reports),
            "book_replay_errors": sum(item["book_replay_errors"] for item in reports),
            "book_replay_synced": bool(reports) and all(item["book_replay_synced"] for item in reports),
            "book_replay_first_error": next((item["book_replay_first_error"] for item in reports if item["book_replay_first_error"] is not None), None),
            "book_replay_final": next((item["book_replay_final"] for item in reversed(reports) if item["book_replay_final"] is not None), None),
            "_clock_ts_values": array("Q"),
            "_clock_cts_values": array("Q"),
        }
        for item in reports:
            aggregate["_clock_ts_values"].extend(item["_clock_ts_values"])
            aggregate["_clock_cts_values"].extend(item["_clock_cts_values"])
        if collect_quotes:
            aggregate["_best_bid_values"] = array("d")
            aggregate["_best_ask_values"] = array("d")
            aggregate["_best_bid_size_values"] = array("d")
            aggregate["_best_ask_size_values"] = array("d")
            for item in reports:
                aggregate["_best_bid_values"].extend(item["_best_bid_values"])
                aggregate["_best_ask_values"].extend(item["_best_ask_values"])
                aggregate["_best_bid_size_values"].extend(item["_best_bid_size_values"])
                aggregate["_best_ask_size_values"].extend(item["_best_ask_size_values"])
        aggregate["zip_crc_checked"] = True
        aggregate["schema_observed"] = aggregate["message_count"] > 0 and aggregate["parse_errors"] == 0
        return aggregate




def audit_trade_event_context(
    path: Path, trade_match_id: str, before: int = 5, after: int = 5,
    symbol: str = SYMBOL,
) -> dict[str, Any]:
    """Return bounded neighboring BTC trades for one exact match identifier."""
    preceding = deque(maxlen=before)
    following = []
    target = None
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row.get("symbol") != symbol:
                continue
            try:
                timestamp = _decimal(row["timestamp"])
                price = _decimal(row["price"])
                size = _decimal(row["size"])
                if timestamp <= 0 or price <= 0 or size <= 0 or row.get("side") not in ("Buy", "Sell"):
                    continue
            except (KeyError, ValueError, InvalidOperation):
                continue
            event = {
                "timestamp_ms": int(timestamp * Decimal(1000)),
                "trdMatchID": row.get("trdMatchID"),
                "side": row.get("side"),
                "price": row.get("price"),
                "size": row.get("size"),
            }
            if target is None:
                if row.get("trdMatchID") == trade_match_id:
                    target = event
                else:
                    preceding.append(event)
            elif len(following) < after:
                following.append(event)
            else:
                break
    return {
        "target_trade": target,
        "preceding_trades": list(preceding),
        "following_trades": following,
    }


def audit_orderbook_event_context(
    path: Path, target_trade_timestamp_ms: int, before: int = 5, after: int = 5,
    symbol: str = SYMBOL,
) -> dict[str, Any]:
    """Return bounded neighboring BTC book messages around a trade on both clocks."""
    windows = {
        clock: {"before": deque(maxlen=before), "after": []}
        for clock in ("ts", "cts")
    }
    with zipfile.ZipFile(path, "r") as archive:
        members = [item for item in archive.infolist() if not item.is_dir()]
        for member in members:
            with archive.open(member, "r") as raw:
                import io
                with io.TextIOWrapper(raw, encoding="utf-8") as stream:
                    for raw_line in stream:
                        if not raw_line.strip():
                            continue
                        try:
                            message = json.loads(
                                raw_line,
                                object_pairs_hook=_reject_duplicate_json_keys,
                                parse_constant=_reject_nonstandard_json_constant,
                            )
                            if not isinstance(message, dict) or message.get("type") not in ("snapshot", "delta"):
                                continue
                            data = message.get("data")
                            if not isinstance(data, dict) or data.get("s") != symbol:
                                continue
                            ts = _required_json_integer(message.get("ts", data.get("ts")))
                            cts = _required_json_integer(message.get("cts"))
                            update_id = _required_json_integer(data.get("u"))
                            sequence = _required_json_integer(data.get("seq"))
                            bids, asks = data.get("b"), data.get("a")
                            if not isinstance(bids, list) or not isinstance(asks, list):
                                continue
                        except (json.JSONDecodeError, TypeError, ValueError):
                            continue
                        event = {
                            "type": message["type"],
                            "ts_ms": ts,
                            "cts_ms": cts,
                            "update_id": update_id,
                            "sequence": sequence,
                            "best_bid": bids[:1],
                            "best_ask": asks[:1],
                        }
                        for clock, timestamp in (("ts", ts), ("cts", cts)):
                            window = windows[clock]
                            if timestamp <= target_trade_timestamp_ms:
                                window["before"].append(event)
                            elif len(window["after"]) < after:
                                window["after"].append(event)
    return {
        clock: {
            "target_trade_timestamp_ms": target_trade_timestamp_ms,
            "events_before_or_at_trade": list(window["before"]),
            "events_after_trade": window["after"],
        }
        for clock, window in windows.items()
    }

def audit_max_age_event_contexts(
    trade_path: Path, book_path: Path, alignment: dict[str, Any],
    symbol: str = SYMBOL,
) -> dict[str, Any]:
    """Build independent bounded contexts for the ts and cts maximum-age trades."""
    contexts = {}
    cache = {}
    for clock in ("ts", "cts"):
        clock_alignment = alignment.get(clock, {})
        target_timestamp = clock_alignment.get("max_age_trade_timestamp_ms")
        target_match_id = clock_alignment.get("max_age_trade_match_id")
        if type(target_timestamp) is not int or not isinstance(target_match_id, str) or not target_match_id:
            continue
        key = (target_timestamp, target_match_id)
        if key not in cache:
            cache[key] = {
                "trade_neighbors": audit_trade_event_context(trade_path, target_match_id, symbol=symbol),
                "book_neighbors": audit_orderbook_event_context(book_path, target_timestamp, symbol=symbol),
            }
        contexts[clock] = {
            "max_age_trade_match_id": target_match_id,
            "max_age_trade_timestamp_ms": target_timestamp,
            **cache[key],
        }
    return contexts


def audit_day_coverage(date_utc: str, trades: dict[str, Any], book: dict[str, Any]) -> dict[str, Any]:
    """Check UTC-day endpoints with explicit venue-specific tolerances."""
    try:
        day = dt.date.fromisoformat(date_utc)
    except (TypeError, ValueError) as exc:
        raise ValueError("archive_date_must_be_iso_utc_date") from exc
    if day.isoformat() != date_utc:
        raise ValueError("archive_date_must_be_iso_utc_date")
    start = dt.datetime.combine(day, dt.time.min, tzinfo=dt.timezone.utc)
    start_ms = int(start.timestamp() * 1000)
    end_ms = start_ms + 86_400_000 - 1

    def trade_us(value):
        if value is None:
            return None
        try:
            return int(_decimal(value) * Decimal(1_000_000))
        except (TypeError, ValueError, InvalidOperation):
            return None

    trade_first_us = trade_us(trades.get("first_timestamp"))
    trade_last_us = trade_us(trades.get("last_timestamp"))
    start_us = start_ms * 1000
    end_us = (start_ms + 86_400_000) * 1000 - 1
    trade_start_lag_us = trade_first_us - start_us if trade_first_us is not None else None
    trade_end_gap_us = end_us - trade_last_us if trade_last_us is not None else None

    def book_int(key):
        value = book.get(key)
        try:
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    book_first_ts = book_int("first_timestamp")
    book_last_ts = book_int("last_timestamp")
    book_first_cts = book_int("first_cts")
    book_last_cts = book_int("last_cts")
    book_start_lag_ms = book_first_ts - start_ms if book_first_ts is not None else None
    book_end_overhang_ms = book_last_ts - end_ms if book_last_ts is not None else None
    book_cts_start_lag_ms = book_first_cts - start_ms if book_first_cts is not None else None
    book_cts_end_overhang_ms = book_last_cts - end_ms if book_last_cts is not None else None

    # Trade archives contain executions, not a continuous heartbeat. Their
    # first/last observed trades define an activity interval; a quiet market
    # can legitimately have no execution near either UTC-day boundary.
    trade_activity_bounds_ok = (
        trade_first_us is not None and trade_last_us is not None
        and start_us <= trade_first_us <= end_us
        and start_us <= trade_last_us <= end_us
        and trade_first_us <= trade_last_us
    )
    # Keep the former one-second endpoint proximity metric as a diagnostic,
    # but do not use it as proof of archive completeness or as the trade gate.
    trade_endpoint_proximity_ok = (
        trade_start_lag_us is not None and 0 <= trade_start_lag_us <= 1_000_000
        and trade_end_gap_us is not None and 0 <= trade_end_gap_us <= 1_000_000
    )
    book_ts_ok = (
        book_start_lag_ms is not None and 0 <= book_start_lag_ms <= 2_000
        and book_end_overhang_ms is not None and 0 <= book_end_overhang_ms <= 2_000
    )
    book_cts_ok = (
        book_cts_start_lag_ms is not None and 0 <= book_cts_start_lag_ms <= 2_000
        and book_cts_end_overhang_ms is not None and 0 <= book_cts_end_overhang_ms <= 2_000
    )
    return {
        "expected_start_ms": start_ms,
        "expected_end_ms": end_ms,
        "trade_first_timestamp_us": trade_first_us,
        "trade_last_timestamp_us": trade_last_us,
        "trade_start_lag_us": trade_start_lag_us,
        "trade_end_gap_us": trade_end_gap_us,
        "trade_coverage_ok": trade_endpoint_proximity_ok,
        "trade_timestamps_within_utc_day": trade_activity_bounds_ok,
        "book_first_ts_ms": book_first_ts,
        "book_last_ts_ms": book_last_ts,
        "book_start_lag_ms": book_start_lag_ms,
        "book_end_overhang_ms": book_end_overhang_ms,
        "book_ts_coverage_ok": book_ts_ok,
        "book_first_cts_ms": book_first_cts,
        "book_last_cts_ms": book_last_cts,
        "book_cts_start_lag_ms": book_cts_start_lag_ms,
        "book_cts_end_overhang_ms": book_cts_end_overhang_ms,
        "book_cts_coverage_ok": book_cts_ok,
    }


def run_audit(
    timeout: float = 60.0, date_utc: str = DATE, symbol: str = SYMBOL
) -> dict[str, Any]:
    trade_url, book_url = archive_urls(date_utc, symbol)
    report: dict[str, Any] = {
        "schema_version": 2,
        "date_utc": date_utc,
        "symbol": symbol,
        "scope": "one-day public trade + linear orderbook archive; integrity, schema, strict book replay, trade activity bounds, UTC-day order-book endpoint coverage and clock alignment",
        "archives": {},
        "overall_status": "REVIEW_REQUIRED",
    }
    with tempfile.TemporaryDirectory(prefix=f"eva-bybit-{symbol.lower()}-audit-") as directory:
        root = Path(directory)
        trade_path = root / "trades.csv.gz"
        book_path = root / "orderbook.data.zip"
        book_ts_values = None
        book_cts_values = None
        try:
            report["archives"]["orderbook_download"] = download_archive(book_url, book_path, timeout)
            book_report = audit_orderbook_archive(book_path, symbol)
            book_ts_values = book_report.pop("_clock_ts_values")
            book_cts_values = book_report.pop("_clock_cts_values")
            report["archives"]["orderbook_audit"] = book_report
        except Exception as exc:
            report["archives"]["orderbook_error"] = f"{type(exc).__name__}:{exc}"
        try:
            report["archives"]["trades_download"] = download_archive(trade_url, trade_path, timeout)
            report["archives"]["trades_audit"] = audit_trade_archive(
                trade_path, symbol, book_ts_values, book_cts_values
            )
            trade_report = report["archives"]["trades_audit"]
            alignment = trade_report.get("clock_alignment", {})
            event_contexts = audit_max_age_event_contexts(trade_path, book_path, alignment, symbol)
            if event_contexts:
                report["event_context"] = event_contexts
        except Exception as exc:
            report["archives"]["trades_error"] = f"{type(exc).__name__}:{exc}"

    trades = report["archives"].get("trades_audit", {})
    book = report["archives"].get("orderbook_audit", {})
    alignment = trades.get("clock_alignment", {})
    coverage = audit_day_coverage(date_utc, trades, book)
    report["day_coverage"] = coverage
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
        and coverage.get("trade_timestamps_within_utc_day") is True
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
        and book.get("book_replay_errors", 0) == 0
        and book.get("book_replay_applied", 0) == book.get("message_count", 0)
        and book.get("book_replay_synced") is True
        and coverage.get("book_ts_coverage_ok") is True
        and coverage.get("book_cts_coverage_ok") is True
    )
    report["overall_status"] = "ARCHIVE_REPLAY_AND_COVERAGE_OK" if trade_ok and book_ok else "REVIEW_REQUIRED"
    report["trade_stream_basic_checks_passed"] = trade_ok
    report["orderbook_stream_basic_checks_passed"] = book_ok
    report["retained_archive_bytes"] = 0
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--date", default=DATE, help="UTC archive date in YYYY-MM-DD format")
    parser.add_argument("--symbol", choices=sorted(SUPPORTED_SYMBOLS), default=SYMBOL)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.timeout > 180:
        parser.error("--timeout must be >0 and <=180 seconds")
    try:
        report = run_audit(args.timeout, args.date, args.symbol)
    except ValueError as exc:
        parser.error(str(exc))
    report["checked_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(rendered)
    print(rendered, end="")
    return 0 if report["overall_status"] == "ARCHIVE_REPLAY_AND_COVERAGE_OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())