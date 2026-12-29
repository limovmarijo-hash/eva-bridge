"""Download and stream-audit one day of public Bybit BTCUSDT archives.

This is a historical data-quality gate only. It never authenticates, trades,
writes to an exchange, or retains the downloaded archives after the run.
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
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, TextIO


DATE = "2026-12-20"
SYMBOL = "BTCUSDT"
TRADE_URL = f"https://public.bybit.com/trading/{SYMBOL}/{SYMBOL}{DATE}.csv.gz"
BOOK_URL = (
    "https://quote-saver.bycsi.com/orderbook/linear/"
    f"{SYMBOL}/{DATE}_{SYMBOL}_ob200.data.zip"
)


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


def audit_trade_stream(stream: TextIO, symbol: str = SYMBOL) -> dict[str, Any]:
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
            if previous_timestamp is not None and timestamp < previous_timestamp:
                timestamp_regressions += 1
            if first_timestamp is None:
                first_timestamp = str(timestamp)
            last_timestamp = str(timestamp)
            previous_timestamp = timestamp
            side_counts[side] += 1
            if "RPI" in row and row["RPI"] is not None:
                rpi_counts[row["RPI"].strip().lower()] += 1
        except (KeyError, ValueError, InvalidOperation):
            invalid_rows += 1

    return {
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


def audit_orderbook_lines(lines, symbol: str = SYMBOL) -> dict[str, Any]:
    message_count = 0
    parse_errors = 0
    symbol_mismatches = 0
    missing_fields = 0
    timestamp_regressions = 0
    update_id_regressions = 0
    sequence_regressions = 0
    reset_snapshots = 0
    message_types: Counter[str] = Counter()
    first_timestamp = None
    last_timestamp = None
    previous_timestamp = None
    previous_update_id = None
    previous_sequence = None
    first_top_keys = None
    first_data_keys = None
    max_bid_levels = 0
    max_ask_levels = 0

    for raw_line in lines:
        if not raw_line.strip():
            continue
        try:
            message = json.loads(raw_line)
        except (json.JSONDecodeError, UnicodeDecodeError):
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
        data = message.get("data")
        if not isinstance(data, dict):
            missing_fields += 1
            continue
        if first_data_keys is None:
            first_data_keys = sorted(data.keys())
        message_symbol = data.get("s")
        if message_symbol is not None and message_symbol != symbol:
            symbol_mismatches += 1

        timestamp = message.get("ts", data.get("ts"))
        try:
            timestamp = int(timestamp)
        except (TypeError, ValueError):
            timestamp = None
            missing_fields += 1
        if timestamp is not None:
            if previous_timestamp is not None and timestamp < previous_timestamp:
                timestamp_regressions += 1
            if first_timestamp is None:
                first_timestamp = timestamp
            last_timestamp = timestamp
            previous_timestamp = timestamp

        update_id = data.get("u")
        try:
            update_id = int(update_id)
        except (TypeError, ValueError):
            update_id = None
            missing_fields += 1
        if update_id is not None:
            if previous_update_id is not None and update_id < previous_update_id:
                if message_type == "snapshot" and update_id == 1:
                    reset_snapshots += 1
                else:
                    update_id_regressions += 1
            previous_update_id = update_id

        sequence = data.get("seq")
        try:
            sequence = int(sequence)
        except (TypeError, ValueError):
            sequence = None
        if sequence is not None:
            if previous_sequence is not None and sequence < previous_sequence:
                sequence_regressions += 1
            previous_sequence = sequence

        bids = data.get("b")
        asks = data.get("a")
        if not isinstance(bids, list) or not isinstance(asks, list):
            missing_fields += 1
        else:
            max_bid_levels = max(max_bid_levels, len(bids))
            max_ask_levels = max(max_ask_levels, len(asks))

    return {
        "message_count": message_count,
        "parse_errors": parse_errors,
        "symbol_mismatches": symbol_mismatches,
        "missing_fields": missing_fields,
        "timestamp_regressions": timestamp_regressions,
        "update_id_regressions": update_id_regressions,
        "sequence_regressions": sequence_regressions,
        "reset_snapshots": reset_snapshots,
        "message_types": dict(message_types),
        "first_timestamp": first_timestamp,
        "last_timestamp": last_timestamp,
        "first_top_level_keys": first_top_keys,
        "first_data_keys": first_data_keys,
        "max_bid_levels": max_bid_levels,
        "max_ask_levels": max_ask_levels,
    }


def audit_trade_archive(path: Path, symbol: str = SYMBOL) -> dict[str, Any]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        return audit_trade_stream(stream, symbol)


def audit_orderbook_archive(path: Path, symbol: str = SYMBOL) -> dict[str, Any]:
    with zipfile.ZipFile(path, "r") as archive:
        members = [item for item in archive.infolist() if not item.is_dir()]
        if not members:
            raise ValueError("orderbook_zip_has_no_data_member")
        reports = []
        for member in members:
            with archive.open(member, "r") as raw:
                import io
                with io.TextIOWrapper(raw, encoding="utf-8") as stream:
                    reports.append(audit_orderbook_lines(stream, symbol))
        aggregate = {
            "member_names": [item.filename for item in members],
            "member_count": len(members),
            "message_count": sum(item["message_count"] for item in reports),
            "parse_errors": sum(item["parse_errors"] for item in reports),
            "symbol_mismatches": sum(item["symbol_mismatches"] for item in reports),
            "missing_fields": sum(item["missing_fields"] for item in reports),
            "timestamp_regressions": sum(item["timestamp_regressions"] for item in reports),
            "update_id_regressions": sum(item["update_id_regressions"] for item in reports),
            "sequence_regressions": sum(item["sequence_regressions"] for item in reports),
            "reset_snapshots": sum(item["reset_snapshots"] for item in reports),
            "message_types": dict(sum((Counter(item["message_types"]) for item in reports), Counter())),
            "first_timestamp": next((item["first_timestamp"] for item in reports if item["first_timestamp"] is not None), None),
            "last_timestamp": next((item["last_timestamp"] for item in reversed(reports) if item["last_timestamp"] is not None), None),
            "first_top_level_keys": next((item["first_top_level_keys"] for item in reports if item["first_top_level_keys"]), None),
            "first_data_keys": next((item["first_data_keys"] for item in reports if item["first_data_keys"]), None),
            "max_bid_levels": max((item["max_bid_levels"] for item in reports), default=0),
            "max_ask_levels": max((item["max_ask_levels"] for item in reports), default=0),
        }
        aggregate["zip_crc_checked"] = True
        aggregate["schema_observed"] = aggregate["message_count"] > 0 and aggregate["parse_errors"] == 0
        return aggregate


def run_audit(timeout: float = 60.0) -> dict[str, Any]:
    report: dict[str, Any] = {
        "schema_version": 1,
        "date_utc": DATE,
        "symbol": SYMBOL,
        "scope": "one-day public trade + linear orderbook archive; stream validation only",
        "archives": {},
        "overall_status": "REVIEW_REQUIRED",
    }
    with tempfile.TemporaryDirectory(prefix="eva-bybit-btc-audit-") as directory:
        root = Path(directory)
        trade_path = root / "trades.csv.gz"
        book_path = root / "orderbook.data.zip"
        try:
            report["archives"]["trades_download"] = download_archive(TRADE_URL, trade_path, timeout)
            report["archives"]["trades_audit"] = audit_trade_archive(trade_path)
        except Exception as exc:
            report["archives"]["trades_error"] = f"{type(exc).__name__}:{exc}"
        try:
            report["archives"]["orderbook_download"] = download_archive(BOOK_URL, book_path, timeout)
            report["archives"]["orderbook_audit"] = audit_orderbook_archive(book_path)
        except Exception as exc:
            report["archives"]["orderbook_error"] = f"{type(exc).__name__}:{exc}"

    trades = report["archives"].get("trades_audit", {})
    book = report["archives"].get("orderbook_audit", {})
    trade_ok = (
        trades.get("schema_ok") is True
        and trades.get("row_count", 0) > 0
        and trades.get("invalid_rows", 0) == 0
        and trades.get("symbol_mismatches", 0) == 0
        and trades.get("timestamp_regressions", 0) == 0
    )
    book_ok = (
        book.get("schema_observed") is True
        and book.get("message_count", 0) > 0
        and book.get("parse_errors", 0) == 0
        and book.get("symbol_mismatches", 0) == 0
        and book.get("missing_fields", 0) == 0
    )
    report["overall_status"] = "ARCHIVE_STREAM_AUDIT_OK" if trade_ok and book_ok else "REVIEW_REQUIRED"
    report["trade_stream_basic_checks_passed"] = trade_ok
    report["orderbook_stream_basic_checks_passed"] = book_ok
    report["retained_archive_bytes"] = 0
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.timeout > 180:
        parser.error("--timeout must be >0 and <=180 seconds")
    report = run_audit(args.timeout)
    report["checked_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\\n"
    with args.output.open("x", encoding="utf-8", newline="\\n") as stream:
        stream.write(rendered)
    print(rendered, end="")
    return 0 if report["overall_status"] == "ARCHIVE_STREAM_AUDIT_OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
