"""Validate one Binance USD-M daily aggTrades archive pair for BTCUSDT and SOLUSDT."""
from __future__ import annotations

import argparse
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

SYMBOLS = ("BTCUSDT", "SOLUSDT")
HEADER = [
    "agg_trade_id", "price", "quantity", "first_trade_id",
    "last_trade_id", "transact_time", "is_buyer_maker",
]


def validate_symbol(root: Path, day: str, symbol: str) -> dict:
    name = f"{symbol}-aggTrades-{day}.zip"
    archive = root / name
    sidecar = root / f"{name}.CHECKSUM"
    expected_sha = re.search(r"[0-9a-fA-F]{64}", sidecar.read_text()).group(0).lower()
    actual_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual_sha != expected_sha:
        raise ValueError("CHECKSUM_MISMATCH")

    day_start = int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    day_end = day_start + 86_400_000

    with zipfile.ZipFile(archive) as zf:
        if zf.testzip() is not None:
            raise ValueError("ZIP_CRC_FAIL")
        members = [member for member in zf.namelist() if not member.endswith("/")]
        if len(members) != 1:
            raise ValueError("ZIP_MEMBER_COUNT")
        with zf.open(members[0]) as raw:
            reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            header = [value.strip().lower() for value in next(reader)]
            if header != HEADER:
                raise ValueError(f"HEADER_MISMATCH:{header!r}")

            rows = 0
            previous_agg_id = previous_timestamp = previous_last_id = None
            agg_id_gaps = agg_id_regressions = timestamp_regressions = 0
            underlying_id_gaps = underlying_id_overlaps = invalid_rows = 0
            buyer_rows = seller_rows = 0
            buyer_base = seller_base = buyer_quote = seller_quote = Decimal(0)
            range_width_sum = 0
            first_timestamp = last_timestamp = None
            first_agg_id = last_agg_id = None

            for row in reader:
                if len(row) != 7:
                    invalid_rows += 1
                    continue
                agg_id = int(row[0])
                price = Decimal(row[1])
                quantity = Decimal(row[2])
                first_id = int(row[3])
                last_id = int(row[4])
                timestamp = int(row[5])
                buyer_maker = row[6].strip().lower()

                if (agg_id <= 0 or price <= 0 or quantity <= 0 or first_id <= 0 or last_id < first_id
                        or timestamp < day_start or timestamp >= day_end
                        or buyer_maker not in ("true", "false")):
                    invalid_rows += 1

                if previous_agg_id is not None:
                    if agg_id <= previous_agg_id:
                        agg_id_regressions += 1
                    elif agg_id > previous_agg_id + 1:
                        agg_id_gaps += agg_id - previous_agg_id - 1
                if previous_timestamp is not None and timestamp < previous_timestamp:
                    timestamp_regressions += 1
                if previous_last_id is not None:
                    if first_id > previous_last_id + 1:
                        underlying_id_gaps += first_id - previous_last_id - 1
                    elif first_id <= previous_last_id:
                        underlying_id_overlaps += previous_last_id - first_id + 1

                previous_agg_id = agg_id
                previous_timestamp = timestamp
                previous_last_id = last_id
                if first_timestamp is None:
                    first_timestamp = timestamp
                    first_agg_id = agg_id
                last_timestamp = timestamp
                last_agg_id = agg_id

                range_width_sum += last_id - first_id + 1
                quote = price * quantity
                if buyer_maker == "true":
                    seller_rows += 1
                    seller_base += quantity
                    seller_quote += quote
                else:
                    buyer_rows += 1
                    buyer_base += quantity
                    buyer_quote += quote
                rows += 1

    timestamps_in_day = (
        first_timestamp is not None
        and day_start <= first_timestamp < day_end
        and day_start <= last_timestamp < day_end
    )
    status = (
        "STRUCTURE_PASS"
        if rows > 0 and timestamps_in_day and agg_id_gaps == 0
        and agg_id_regressions == 0 and timestamp_regressions == 0 and invalid_rows == 0
        else "REVIEW_REQUIRED"
    )
    return {
        "symbol": symbol,
        "sha256": "PASS",
        "published_sha256": expected_sha,
        "actual_sha256": actual_sha,
        "zip_bytes": archive.stat().st_size,
        "zip_crc": "PASS",
        "header": HEADER,
        "rows": rows,
        "first_agg_trade_id": first_agg_id,
        "last_agg_trade_id": last_agg_id,
        "agg_trade_id_gaps": agg_id_gaps,
        "agg_trade_id_regressions": agg_id_regressions,
        "timestamp_regressions": timestamp_regressions,
        "first_timestamp_utc": dt.datetime.fromtimestamp(first_timestamp / 1000, dt.timezone.utc).isoformat() if first_timestamp else None,
        "last_timestamp_utc": dt.datetime.fromtimestamp(last_timestamp / 1000, dt.timezone.utc).isoformat() if last_timestamp else None,
        "timestamps_within_utc_day": timestamps_in_day,
        "invalid_rows": invalid_rows,
        "underlying_trade_id_range_width_sum": range_width_sum,
        "underlying_trade_id_gaps_between_ranges": underlying_id_gaps,
        "underlying_trade_id_overlaps": underlying_id_overlaps,
        "buyer_aggressor_rows": buyer_rows,
        "seller_aggressor_rows": seller_rows,
        "buyer_aggressor_base_qty": str(buyer_base),
        "seller_aggressor_base_qty": str(seller_base),
        "total_base_qty": str(buyer_base + seller_base),
        "buyer_aggressor_quote_notional": str(buyer_quote),
        "seller_aggressor_quote_notional": str(seller_quote),
        "total_quote_notional": str(buyer_quote + seller_quote),
        "status": status,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True, help="UTC date YYYY-MM-DD")
    parser.add_argument("--input-dir", type=Path, help="Optional directory containing the two symbol ZIPs and checksum sidecars")
    args = parser.parse_args()
    day = dt.date.fromisoformat(args.date).isoformat()
    root = args.input_dir.resolve() if args.input_dir else (Path(os.environ["LOCALAPPDATA"]) / "EVA" / "Project2-Data-Staging" / day / "aggTrades")
    report = {
        "market": "Binance USD-M Futures",
        "dataset": "aggTrades",
        "date_utc": day,
        "results": [],
        "limitations": [
            "Underlying trade-ID range gaps are recorded, not automatically treated as missing archive rows.",
            "aggTrades is not full L2 and does not provide queue position or maker-fill probability.",
        ],
    }
    for symbol in SYMBOLS:
        try:
            result = validate_symbol(root, day, symbol)
        except Exception as exc:
            result = {"symbol": symbol, "status": "REJECTED", "detail": f"{type(exc).__name__}:{exc}"}
        report["results"].append(result)
    report["overall_status"] = (
        "STRUCTURE_PASS"
        if all(item["status"] == "STRUCTURE_PASS" for item in report["results"])
        else "REVIEW_REQUIRED"
    )
    output = root / f"aggtrades_validation_{day}.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"overall_status": report["overall_status"], "report": str(output),
                      "results": report["results"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
