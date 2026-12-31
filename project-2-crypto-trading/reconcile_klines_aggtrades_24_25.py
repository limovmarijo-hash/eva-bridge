"""Reconcile Binance USD-M daily Klines against validated aggTrades totals.

Run locally after the 24-25 Dec archives and aggTrades validation report are present.
Uses only Python's standard library. No data is modified.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import zipfile
from decimal import Decimal
from pathlib import Path

BASE = (
    Path(os.environ["LOCALAPPDATA"])
    / "EVA"
    / "Project2-Data-Staging"
    / "2026-12-24_to_2026-12-25"
)
AGG_REPORT = BASE / "aggtrades_2026-12-24_25_validation.json"
KLINE_DIR = BASE / "klines_1d"
OUTPUT = BASE / "kline_aggtrades_reconciliation_24_25.json"
EXPECTED_HEADER = [
    "open_time", "open", "high", "low", "close", "volume",
    "close_time", "quote_volume", "count", "taker_buy_volume",
    "taker_buy_quote_volume", "ignore",
]
DATES = ("2026-12-24", "2026-12-25")
SYMBOLS = ("BTCUSDT", "SOLUSDT")


def validate_one(day: str, symbol: str, agg: dict) -> dict:
    name = f"{symbol}-1d-{day}.zip"
    archive = KLINE_DIR / name
    checksum_file = KLINE_DIR / f"{name}.CHECKSUM"
    expected_sha = re.search(r"[0-9a-fA-F]{64}", checksum_file.read_text()).group(0).lower()
    actual_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual_sha != expected_sha:
        raise ValueError("CHECKSUM_MISMATCH")

    with zipfile.ZipFile(archive) as zf:
        if zf.testzip() is not None:
            raise ValueError("ZIP_CRC_FAIL")
        members = [member for member in zf.namelist() if not member.endswith("/")]
        if len(members) != 1:
            raise ValueError("ZIP_MEMBER_COUNT")
        with zf.open(members[0]) as raw:
            rows = [
                row for row in csv.reader(
                    io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
                ) if row
            ]

    if len(rows) != 2 or [value.strip().lower() for value in rows[0]] != EXPECTED_HEADER:
        raise ValueError("HEADER_OR_ROW_COUNT_MISMATCH")
    row = rows[1]
    if len(row) != 12:
        raise ValueError("COLUMN_COUNT_MISMATCH")

    open_ms = int(row[0])
    close_ms = int(row[6])
    kline_base = Decimal(row[5])
    kline_quote = Decimal(row[7])
    kline_trades = int(row[8])
    kline_buy_base = Decimal(row[9])
    kline_buy_quote = Decimal(row[10])

    day_start = int(
        dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp() * 1000
    )
    day_end = day_start + 86_400_000
    time_ok = open_ms == day_start and day_start <= close_ms < day_end

    source = agg["dates"][day][symbol]
    base_diff = kline_base - Decimal(source["total_base_qty"])
    quote_diff = kline_quote - Decimal(source["total_quote_notional"])
    buy_base_diff = kline_buy_base - Decimal(source["buyer_aggressor_base_qty"])
    buy_quote_diff = kline_buy_quote - Decimal(source["buyer_aggressor_quote_notional"])
    exact = all(diff == 0 for diff in (base_diff, quote_diff, buy_base_diff, buy_quote_diff))

    return {
        "day": day,
        "symbol": symbol,
        "sha256": "PASS",
        "zip_crc": "PASS",
        "header": "PASS",
        "rows": 1,
        "kline_trade_count": kline_trades,
        "agg_underlying_id_range_width": int(source["underlying_trade_id_range_width_sum"]),
        "trade_count_minus_id_width": kline_trades - int(source["underlying_trade_id_range_width_sum"]),
        "base_volume_difference": str(base_diff),
        "quote_volume_difference": str(quote_diff),
        "taker_buy_base_difference": str(buy_base_diff),
        "taker_buy_quote_difference": str(buy_quote_diff),
        "daily_time_bounds_pass": time_ok,
        "volume_reconciled": exact,
        "status": "VOLUME_RECONCILED" if exact and time_ok else "REVIEW_REQUIRED",
    }


def main() -> None:
    agg = json.loads(AGG_REPORT.read_text(encoding="utf-8"))
    if agg.get("overall_status") != "STRUCTURE_PASS":
        raise ValueError("AGGTRADES_STRUCTURE_REPORT_NOT_PASS")

    report = {
        "market": "Binance USD-M Futures",
        "date_range": "2026-12-24 to 2026-12-25",
        "results": [],
        "limitations": [
            "Daily Kline is an aggregate cross-check, not an execution replay or L2 reconstruction.",
            "Kline trade count is not assumed to equal aggTrades underlying ID-range width.",
        ],
    }
    for day in DATES:
        for symbol in SYMBOLS:
            try:
                result = validate_one(day, symbol, agg)
            except Exception as exc:
                result = {
                    "day": day,
                    "symbol": symbol,
                    "status": "REJECTED",
                    "detail": f"{type(exc).__name__}:{exc}",
                }
            report["results"].append(result)

    report["overall_status"] = (
        "VOLUME_RECONCILED"
        if all(item["status"] == "VOLUME_RECONCILED" for item in report["results"])
        else "REVIEW_REQUIRED"
    )
    OUTPUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"overall_status": report["overall_status"], "report": str(OUTPUT),
                      "results": report["results"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
