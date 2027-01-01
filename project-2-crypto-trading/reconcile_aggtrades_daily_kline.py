"""Reconcile one UTC day's USD-M aggTrades summary against the official 1d Kline."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import zipfile
from decimal import Decimal
from pathlib import Path

HEADER = [
    "open_time", "open", "high", "low", "close", "volume",
    "close_time", "quote_volume", "count", "taker_buy_volume",
    "taker_buy_quote_volume", "ignore",
]
SYMBOLS = ("BTCUSDT", "SOLUSDT")


def reconcile(day: str, symbol: str, agg: dict, kline_dir: Path) -> dict:
    name = f"{symbol}-1d-{day}.zip"
    archive = kline_dir / name
    sidecar = kline_dir / f"{name}.CHECKSUM"
    expected_sha = re.search(r"[0-9a-fA-F]{64}", sidecar.read_text()).group(0).lower()
    actual_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual_sha != expected_sha:
        raise ValueError("KLINE_CHECKSUM_MISMATCH")

    with zipfile.ZipFile(archive) as zf:
        if zf.testzip() is not None:
            raise ValueError("KLINE_ZIP_CRC_FAIL")
        members = [member for member in zf.namelist() if not member.endswith("/")]
        if len(members) != 1:
            raise ValueError("KLINE_ZIP_MEMBER_COUNT")
        with zf.open(members[0]) as raw:
            rows = [r for r in csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")) if r]
    if len(rows) != 2 or [v.strip().lower() for v in rows[0]] != HEADER or len(rows[1]) != 12:
        raise ValueError("KLINE_HEADER_OR_ROW_COUNT")

    row = rows[1]
    open_ms, close_ms = int(row[0]), int(row[6])
    start = int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    end = start + 86_400_000
    if open_ms != start or not start <= close_ms < end:
        raise ValueError("KLINE_UTC_DAY_BOUNDS")

    k_base, k_quote = Decimal(row[5]), Decimal(row[7])
    k_count = int(row[8])
    k_buy_base, k_buy_quote = Decimal(row[9]), Decimal(row[10])
    base_diff = k_base - Decimal(agg["total_base_qty"])
    quote_diff = k_quote - Decimal(agg["total_quote_notional"])
    buy_base_diff = k_buy_base - Decimal(agg["buyer_aggressor_base_qty"])
    buy_quote_diff = k_buy_quote - Decimal(agg["buyer_aggressor_quote_notional"])
    exact = all(x == 0 for x in (base_diff, quote_diff, buy_base_diff, buy_quote_diff))
    id_width = int(agg["underlying_trade_id_range_width_sum"])

    return {
        "symbol": symbol,
        "kline_sha256": "PASS",
        "kline_zip_crc": "PASS",
        "kline_schema": "PASS",
        "kline_utc_day_bounds": "PASS",
        "base_volume_difference": str(base_diff),
        "quote_volume_difference": str(quote_diff),
        "taker_buy_base_difference": str(buy_base_diff),
        "taker_buy_quote_difference": str(buy_quote_diff),
        "kline_trade_count": k_count,
        "agg_underlying_id_range_width": id_width,
        "trade_count_minus_id_width": k_count - id_width,
        "volume_reconciled": exact,
        "status": "VOLUME_RECONCILED" if exact else "REVIEW_REQUIRED",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True, help="UTC date YYYY-MM-DD")
    parser.add_argument("--aggtrades-dir", required=True, type=Path)
    parser.add_argument("--kline-dir", required=True, type=Path)
    args = parser.parse_args()
    day = dt.date.fromisoformat(args.date).isoformat()
    agg_path = args.aggtrades_dir / f"aggtrades_validation_{day}.json"
    agg_report = json.loads(agg_path.read_text(encoding="utf-8"))
    if agg_report.get("overall_status") != "STRUCTURE_PASS":
        raise ValueError("AGGTRADES_STRUCTURE_REPORT_NOT_PASS")
    by_symbol = {item["symbol"]: item for item in agg_report["results"]}

    report = {"date_utc": day, "market": "Binance USD-M Futures", "results": []}
    for symbol in SYMBOLS:
        try:
            item = reconcile(day, symbol, by_symbol[symbol], args.kline_dir)
        except Exception as exc:
            item = {"symbol": symbol, "status": "REJECTED",
                    "detail": f"{type(exc).__name__}:{exc}"}
        report["results"].append(item)
    report["overall_status"] = (
        "VOLUME_RECONCILED"
        if all(item["status"] == "VOLUME_RECONCILED" for item in report["results"])
        else "REVIEW_REQUIRED"
    )
    output = args.aggtrades_dir / f"kline_reconciliation_{day}.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"overall_status": report["overall_status"], "report": str(output),
                      "results": report["results"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
