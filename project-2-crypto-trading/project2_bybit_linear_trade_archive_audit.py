"""Streaming integrity/schema audit for Bybit public linear trade archives.

Historical/PAPER-only. This is a data-source audit, not a trading signal or
execution simulation. Trade rows are never retained in the aggregate report.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import tempfile
import urllib.request
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, TextIO

TRAINING_DATES = ("2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29")
SYMBOLS = ("BTCUSDT", "SOLUSDT")
EXPECTED_COLUMNS = (
    "timestamp", "symbol", "side", "size", "price", "tickDirection",
    "trdMatchID", "grossValue", "homeNotional", "foreignNotional", "RPI",
)
CHUNK_SIZE = 1024 * 1024
MAX_ARCHIVE_BYTES = 250_000_000


def archive_specs() -> list[dict[str, str]]:
    return [
        {
            "symbol": symbol,
            "date": day,
            "url": f"https://public.bybit.com/trading/{symbol}/{symbol}{day}.csv.gz",
        }
        for symbol in SYMBOLS
        for day in TRAINING_DATES
    ]


def _utc_day_bounds(date_utc: str) -> tuple[Decimal, Decimal]:
    try:
        day = dt.date.fromisoformat(date_utc)
    except (TypeError, ValueError):
        raise ValueError("trade_archive_date_must_be_iso_utc_date") from None
    if day.isoformat() != date_utc or date_utc not in TRAINING_DATES:
        raise ValueError("trade_archive_date_outside_training_allowlist")
    start = dt.datetime.combine(day, dt.time.min, tzinfo=dt.timezone.utc)
    start_seconds = Decimal(str(int(start.timestamp())))
    return start_seconds, start_seconds + Decimal(86_400)


def _decimal_field(row: dict[str, str], name: str, *, positive: bool = False) -> Decimal:
    raw = row.get(name)
    if not isinstance(raw, str) or not raw:
        raise ValueError(f"trade_row_missing_{name}")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"trade_row_invalid_{name}") from None
    if not value.is_finite() or (positive and value <= 0):
        raise ValueError(f"trade_row_out_of_range_{name}")
    return value


def analyze_trade_csv(
    stream: TextIO,
    symbol: str,
    date_utc: str,
) -> dict[str, Any]:
    """Stream and validate one daily trade CSV without retaining trade rows."""
    if symbol not in SYMBOLS:
        raise ValueError("unsupported_bybit_linear_symbol")
    day_start, day_end = _utc_day_bounds(date_utc)
    reader = csv.DictReader(stream)
    if tuple(reader.fieldnames or ()) != EXPECTED_COLUMNS:
        raise ValueError("trade_archive_csv_header_mismatch")

    count = 0
    buy_count = 0
    sell_count = 0
    rpi_count = 0
    non_rpi_count = 0
    increasing = 0
    decreasing = 0
    equal_timestamp = 0
    min_timestamp: Decimal | None = None
    max_timestamp: Decimal | None = None
    max_timestamp_fraction_digits = 0
    previous_timestamp: Decimal | None = None

    for row_number, row in enumerate(reader, start=2):
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"trade_archive_csv_row_shape_invalid:{row_number}")
        if row.get("symbol") != symbol:
            raise ValueError(f"trade_archive_symbol_mismatch:{row_number}")
        side = row.get("side")
        if side == "Buy":
            buy_count += 1
        elif side == "Sell":
            sell_count += 1
        else:
            raise ValueError(f"trade_archive_invalid_taker_side:{row_number}")

        rpi = row.get("RPI")
        if rpi == "1":
            rpi_count += 1
        elif rpi == "0":
            non_rpi_count += 1
        else:
            raise ValueError(f"trade_archive_invalid_rpi_flag:{row_number}")

        timestamp = _decimal_field(row, "timestamp")
        if timestamp < day_start or timestamp >= day_end:
            raise ValueError(f"trade_archive_timestamp_outside_utc_day:{row_number}")
        _decimal_field(row, "price", positive=True)
        _decimal_field(row, "size", positive=True)
        if not row.get("trdMatchID"):
            raise ValueError(f"trade_archive_missing_trade_match_id:{row_number}")

        fraction_digits = max(0, -timestamp.as_tuple().exponent)
        max_timestamp_fraction_digits = max(
            max_timestamp_fraction_digits, fraction_digits
        )
        min_timestamp = timestamp if min_timestamp is None else min(min_timestamp, timestamp)
        max_timestamp = timestamp if max_timestamp is None else max(max_timestamp, timestamp)
        if previous_timestamp is not None:
            if timestamp > previous_timestamp:
                increasing += 1
            elif timestamp < previous_timestamp:
                decreasing += 1
            else:
                equal_timestamp += 1
        previous_timestamp = timestamp
        count += 1

    if count == 0:
        raise ValueError("trade_archive_has_no_rows")
    if buy_count + sell_count != count:
        raise ValueError("trade_archive_side_count_mismatch")
    if rpi_count + non_rpi_count != count:
        raise ValueError("trade_archive_rpi_count_mismatch")
    return {
        "symbol": symbol,
        "date": date_utc,
        "records": count,
        "buy_taker_records": buy_count,
        "sell_taker_records": sell_count,
        "rpi_trade_records": rpi_count,
        "non_rpi_trade_records": non_rpi_count,
        "min_timestamp_seconds": str(min_timestamp),
        "max_timestamp_seconds": str(max_timestamp),
        "max_timestamp_fraction_digits": max_timestamp_fraction_digits,
        "increasing_adjacent_timestamps": increasing,
        "decreasing_adjacent_timestamps": decreasing,
        "equal_adjacent_timestamps": equal_timestamp,
    }


def inspect_archive(
    spec: dict[str, str],
    *,
    opener=urllib.request.urlopen,
) -> dict[str, Any]:
    """Download one pinned-scope public archive and validate gzip/CSV to EOF."""
    if spec.get("symbol") not in SYMBOLS or spec.get("date") not in TRAINING_DATES:
        raise ValueError("trade_archive_spec_outside_training_allowlist")
    expected_url = (
        f"https://public.bybit.com/trading/{spec['symbol']}/"
        f"{spec['symbol']}{spec['date']}.csv.gz"
    )
    if spec.get("url") != expected_url:
        raise ValueError("trade_archive_url_does_not_match_allowlist")
    digest = hashlib.sha256()
    total_bytes = 0
    with tempfile.TemporaryDirectory(prefix="eva-p2-trades-") as temp:
        path = Path(temp) / "trades.csv.gz"
        request = urllib.request.Request(
            expected_url, headers={"User-Agent": "EVA-Project2-trade-archive-audit/1"}
        )
        with opener(request, timeout=180) as response, path.open("wb") as target:
            status = response.status if hasattr(response, "status") else response.getcode()
            if status != 200:
                raise RuntimeError(f"unexpected_http_status:{status}")
            while True:
                chunk = response.read(CHUNK_SIZE)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > MAX_ARCHIVE_BYTES:
                    raise ValueError("trade_archive_download_size_limit_exceeded")
                digest.update(chunk)
                target.write(chunk)

        with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
            report = analyze_trade_csv(stream, spec["symbol"], spec["date"])
        return {
            **report,
            "archive_bytes": total_bytes,
            "archive_sha256": digest.hexdigest(),
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="optional aggregate JSON report path")
    args = parser.parse_args()
    reports = []
    for spec in archive_specs():
        report = inspect_archive(spec)
        reports.append(report)
        print(json.dumps(report, sort_keys=True))
    if args.output is not None:
        args.output.write_text(
            json.dumps({"archives": reports}, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"bybit_linear_trade_archives_validated={len(reports)}/8")
    return 0 if len(reports) == 8 else 1


if __name__ == "__main__":
    raise SystemExit(main())
