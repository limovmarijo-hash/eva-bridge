"""Validate 7 days of USD-M 1m Klines and reconcile minute sums to 1d Klines."""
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

BASE = Path(os.environ["LOCALAPPDATA"]) / "EVA" / "Project2-Data-Staging" / "2026-12-20_to_2026-12-26"
MINUTE_DIR = BASE / "klines_1m"
DAILY_DIR = BASE / "klines_1d"
OUTPUT = BASE / "klines_1m_week_validation.json"
DATES = tuple(f"2026-12-{day:02d}" for day in range(20, 27))
SYMBOLS = ("BTCUSDT", "SOLUSDT")
HEADER = [
    "open_time", "open", "high", "low", "close", "volume",
    "close_time", "quote_volume", "count", "taker_buy_volume",
    "taker_buy_quote_volume", "ignore",
]


def read_archive(path: Path, day: str, interval_ms: int, expected_rows: int) -> dict:
    sidecar = path.with_name(path.name + ".CHECKSUM")
    expected_sha = re.search(r"[0-9a-fA-F]{64}", sidecar.read_text()).group(0).lower()
    actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual_sha != expected_sha:
        raise ValueError("CHECKSUM_MISMATCH")
    with zipfile.ZipFile(path) as zf:
        if zf.testzip() is not None:
            raise ValueError("ZIP_CRC_FAIL")
        members = [name for name in zf.namelist() if not name.endswith("/")]
        if len(members) != 1:
            raise ValueError("ZIP_MEMBER_COUNT")
        with zf.open(members[0]) as raw:
            rows = [r for r in csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")) if r]
    if len(rows) != expected_rows + 1 or [v.strip().lower() for v in rows[0]] != HEADER:
        raise ValueError(f"HEADER_OR_ROW_COUNT:{len(rows)}")
    data = rows[1:]
    day_start = int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    sums = {"volume": Decimal(0), "quote_volume": Decimal(0),
            "taker_buy_volume": Decimal(0), "taker_buy_quote_volume": Decimal(0)}
    trade_count = 0
    first_open = last_open = None
    for index, row in enumerate(data):
        if len(row) != 12:
            raise ValueError("COLUMN_COUNT")
        open_ms = int(row[0])
        close_ms = int(row[6])
        expected_open = day_start + index * interval_ms
        if open_ms != expected_open or close_ms != open_ms + interval_ms - 1:
            raise ValueError(f"TIME_GRID_MISMATCH_AT_ROW:{index}")
        o, h, low, c = map(Decimal, row[1:5])
        vol, quote = Decimal(row[5]), Decimal(row[7])
        count = int(row[8])
        buy_vol, buy_quote = Decimal(row[9]), Decimal(row[10])
        if min(o, h, low, c) <= 0 or h < max(o, c, low) or low > min(o, c):
            raise ValueError(f"OHLC_INVALID_AT_ROW:{index}")
        if min(vol, quote, buy_vol, buy_quote) < 0 or count < 0:
            raise ValueError(f"NEGATIVE_VOLUME_OR_COUNT_AT_ROW:{index}")
        if buy_vol > vol or buy_quote > quote:
            raise ValueError(f"TAKER_BUY_EXCEEDS_TOTAL_AT_ROW:{index}")
        for key, value in (("volume", vol), ("quote_volume", quote),
                           ("taker_buy_volume", buy_vol), ("taker_buy_quote_volume", buy_quote)):
            sums[key] += value
        trade_count += count
        if first_open is None:
            first_open = open_ms
        last_open = open_ms
    return {
        "sha256": "PASS",
        "zip_crc": "PASS",
        "header": "PASS",
        "row_count": len(data),
        "first_open_time_ms": first_open,
        "last_open_time_ms": last_open,
        "minute_grid": "PASS",
        "trade_count_sum": trade_count,
        "sums": {key: str(value) for key, value in sums.items()},
    }


def main() -> None:
    report = {"date_range": "2026-12-20 to 2026-12-26", "market": "Binance USD-M Futures",
              "results": [], "limitations": [
                  "This validates 1m and 1d Kline files; it does not reconstruct 1m bars from aggTrades.",
                  "Kline validation is not a strategy, execution or profitability test.",
              ]}
    for day in DATES:
        for symbol in SYMBOLS:
            item = {"day": day, "symbol": symbol}
            try:
                minute = read_archive(MINUTE_DIR / f"{symbol}-1m-{day}.zip", day, 60_000, 1440)
                daily = read_archive(DAILY_DIR / f"{symbol}-1d-{day}.zip", day, 86_400_000, 1)
                exact = all(minute["sums"][key] == daily["sums"][key]
                            for key in ("volume", "quote_volume", "taker_buy_volume", "taker_buy_quote_volume"))
                count_exact = minute["trade_count_sum"] == daily["trade_count_sum"]
                item.update({
                    "minute_validation": minute,
                    "daily_validation": daily,
                    "volume_sums_exact_to_daily": exact,
                    "trade_count_exact_to_daily": count_exact,
                    "trade_count_difference": minute["trade_count_sum"] - daily["trade_count_sum"],
                    "status": "PASS" if exact and count_exact else "REVIEW_REQUIRED",
                })
            except Exception as exc:
                item.update({"status": "REJECTED", "detail": f"{type(exc).__name__}:{exc}"})
            report["results"].append(item)
    report["overall_status"] = "PASS" if all(x["status"] == "PASS" for x in report["results"]) else "REVIEW_REQUIRED"
    OUTPUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"overall_status": report["overall_status"], "report": str(OUTPUT),
                      "results": report["results"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
