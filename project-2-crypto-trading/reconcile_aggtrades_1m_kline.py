"""Read-only per-minute reconciliation of USD-M aggTrades against 1m Klines.

The comparison uses Decimal arithmetic and the convention:
    difference = 1m Kline - aggTrades
It never modifies source archives.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import zipfile
from decimal import Decimal, getcontext
from pathlib import Path
from typing import Iterable

getcontext().prec = 40

AGG_HEADER = [
    "agg_trade_id", "price", "quantity", "first_trade_id",
    "last_trade_id", "transact_time", "is_buyer_maker",
]
KLINE_HEADER = [
    "open_time", "open", "high", "low", "close", "volume",
    "close_time", "quote_volume", "count", "taker_buy_volume",
    "taker_buy_quote_volume", "ignore",
]
METRICS = (
    "base_volume",
    "quote_volume",
    "taker_buy_base",
    "taker_buy_quote",
)
ZERO = Decimal("0")


def minute_open_ms(timestamp_ms: int) -> int:
    """Return the UTC minute open-time bucket for a millisecond timestamp."""
    return (timestamp_ms // 60_000) * 60_000


def empty_totals() -> dict[str, Decimal]:
    return {key: ZERO for key in METRICS}


def add_aggtrade_row(
    totals: dict[int, dict[str, Decimal]],
    row: list[str],
    day_start_ms: int,
    day_end_ms: int,
) -> int:
    """Validate and add one seven-column aggTrades row; return timestamp_ms."""
    if len(row) != 7:
        raise ValueError("AGGTRADES_COLUMN_COUNT")
    price = Decimal(row[1])
    quantity = Decimal(row[2])
    timestamp_ms = int(row[5])
    maker_text = row[6].strip().lower()
    if price <= 0 or quantity <= 0:
        raise ValueError("AGGTRADES_NON_POSITIVE_PRICE_OR_QTY")
    if maker_text not in {"true", "false"}:
        raise ValueError("AGGTRADES_INVALID_IS_BUYER_MAKER")
    if not day_start_ms <= timestamp_ms < day_end_ms:
        raise ValueError("AGGTRADES_TIMESTAMP_OUTSIDE_UTC_DAY")
    bucket = minute_open_ms(timestamp_ms)
    target = totals.setdefault(bucket, empty_totals())
    quote = price * quantity
    target["base_volume"] += quantity
    target["quote_volume"] += quote
    if maker_text == "false":
        target["taker_buy_base"] += quantity
        target["taker_buy_quote"] += quote
    return timestamp_ms


def compare_minute_maps(
    agg: dict[int, dict[str, Decimal]],
    kline: dict[int, dict[str, Decimal]],
    minute_starts: Iterable[int],
) -> tuple[list[dict], dict[str, Decimal]]:
    """Compare Kline minus aggTrades for each minute, zero-filling empty minutes."""
    mismatches: list[dict] = []
    sums = empty_totals()
    for minute in minute_starts:
        a = agg.get(minute, empty_totals())
        k = kline.get(minute, empty_totals())
        delta = {metric: k[metric] - a[metric] for metric in METRICS}
        for metric in METRICS:
            sums[metric] += delta[metric]
        if any(value != 0 for value in delta.values()):
            delta["seller_base_difference"] = delta["base_volume"] - delta["taker_buy_base"]
            delta["seller_quote_difference"] = delta["quote_volume"] - delta["taker_buy_quote"]
            mismatches.append({"minute_open_time_ms": minute, **delta})
    return mismatches, sums


def mismatch_ranges(mismatches: list[dict]) -> list[dict]:
    """Group consecutive mismatch minutes and sum their four deltas."""
    if not mismatches:
        return []
    ordered = sorted(mismatches, key=lambda item: item["minute_open_time_ms"])
    ranges: list[dict] = []
    current = None
    for item in ordered:
        minute = item["minute_open_time_ms"]
        if current is None or minute != current["end_minute_open_time_ms"] + 60_000:
            current = {
                "start_minute_open_time_ms": minute,
                "end_minute_open_time_ms": minute,
                "minute_count": 1,
                **empty_totals(),
            }
            ranges.append(current)
        else:
            current["end_minute_open_time_ms"] = minute
            current["minute_count"] += 1
        for metric in METRICS:
            current[metric] += item[metric]
        current["seller_base_difference"] = current["base_volume"] - current["taker_buy_base"]
        current["seller_quote_difference"] = current["quote_volume"] - current["taker_buy_quote"]
    return ranges


def verify_archive(path: Path) -> tuple[str, str]:
    sidecar = Path(str(path) + ".CHECKSUM")
    if not sidecar.is_file():
        raise ValueError(f"CHECKSUM_SIDECAR_MISSING:{path.name}")
    match = re.search(r"[0-9a-fA-F]{64}", sidecar.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"CHECKSUM_SIDECAR_INVALID:{path.name}")
    expected = match.group(0).lower()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != expected:
        raise ValueError(f"CHECKSUM_MISMATCH:{path.name}")
    with zipfile.ZipFile(path) as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f"ZIP_CRC_FAIL:{path.name}:{bad_member}")
        members = [name for name in archive.namelist() if not name.endswith("/")]
        if len(members) != 1:
            raise ValueError(f"ZIP_MEMBER_COUNT:{path.name}:{len(members)}")
    return expected, actual


def find_unique(root: Path, filename: str) -> Path:
    matches = list(root.rglob(filename))
    if len(matches) != 1:
        raise ValueError(f"EXPECTED_ONE_FILE:{filename}:FOUND:{len(matches)}")
    return matches[0]


def utc_day_bounds(day: str) -> tuple[int, int]:
    start = dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc)
    start_ms = int(start.timestamp() * 1000)
    return start_ms, start_ms + 86_400_000


def read_aggtrades(path: Path, day: str) -> tuple[dict[int, dict[str, Decimal]], dict]:
    expected_sha, actual_sha = verify_archive(path)
    start_ms, end_ms = utc_day_bounds(day)
    totals: dict[int, dict[str, Decimal]] = {}
    rows = 0
    first_ts = last_ts = None
    last_agg_id = None
    with zipfile.ZipFile(path) as archive:
        member = next(name for name in archive.namelist() if not name.endswith("/"))
        with archive.open(member) as raw:
            reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            header = next(reader, None)
            if header != AGG_HEADER:
                raise ValueError(f"AGGTRADES_HEADER_MISMATCH:{path.name}")
            for row in reader:
                if not row:
                    continue
                agg_id = int(row[0])
                if last_agg_id is not None and agg_id <= last_agg_id:
                    raise ValueError(f"AGGTRADES_ID_NOT_STRICTLY_INCREASING:{path.name}")
                last_agg_id = agg_id
                timestamp_ms = add_aggtrade_row(totals, row, start_ms, end_ms)
                if last_ts is not None and timestamp_ms < last_ts:
                    raise ValueError(f"AGGTRADES_TIMESTAMP_REGRESSION:{path.name}")
                if first_ts is None:
                    first_ts = timestamp_ms
                last_ts = timestamp_ms
                rows += 1
    return totals, {
        "path": str(path),
        "sha256": actual_sha,
        "published_sha256": expected_sha,
        "zip_crc": "PASS",
        "row_count": rows,
        "minute_count_with_trades": len(totals),
        "first_timestamp_utc": _iso_ms(first_ts),
        "last_timestamp_utc": _iso_ms(last_ts),
    }


def read_1m_klines(path: Path, day: str) -> tuple[dict[int, dict[str, Decimal]], dict]:
    expected_sha, actual_sha = verify_archive(path)
    start_ms, _ = utc_day_bounds(day)
    totals: dict[int, dict[str, Decimal]] = {}
    with zipfile.ZipFile(path) as archive:
        member = next(name for name in archive.namelist() if not name.endswith("/"))
        with archive.open(member) as raw:
            reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            header = next(reader, None)
            if header != KLINE_HEADER:
                raise ValueError(f"KLINE_HEADER_MISMATCH:{path.name}")
            count = 0
            for row in reader:
                if not row:
                    continue
                if len(row) != 12:
                    raise ValueError(f"KLINE_COLUMN_COUNT:{path.name}")
                open_ms = int(row[0])
                expected_open = start_ms + count * 60_000
                if open_ms != expected_open or int(row[6]) != open_ms + 59_999:
                    raise ValueError(f"KLINE_TIME_GRID_MISMATCH:{path.name}:{count}")
                totals[open_ms] = {
                    "base_volume": Decimal(row[5]),
                    "quote_volume": Decimal(row[7]),
                    "taker_buy_base": Decimal(row[9]),
                    "taker_buy_quote": Decimal(row[10]),
                }
                count += 1
    if count != 1440:
        raise ValueError(f"KLINE_ROW_COUNT:{path.name}:{count}")
    return totals, {
        "path": str(path),
        "sha256": actual_sha,
        "published_sha256": expected_sha,
        "zip_crc": "PASS",
        "row_count": count,
    }


def read_expected_daily_delta(
    agg_root: Path, day: str, symbol: str
) -> tuple[Path, dict[str, Decimal]]:
    report_path = find_unique(agg_root, f"kline_reconciliation_{day}.json")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    matches = [item for item in report.get("results", []) if item.get("symbol") == symbol]
    if len(matches) != 1:
        raise ValueError(f"DAILY_RECONCILIATION_SYMBOL_MISSING:{day}:{symbol}")
    result = matches[0]
    expected = {
        "base_volume": Decimal(result["base_volume_difference"]),
        "quote_volume": Decimal(result["quote_volume_difference"]),
        "taker_buy_base": Decimal(result["taker_buy_base_difference"]),
        "taker_buy_quote": Decimal(result["taker_buy_quote_difference"]),
    }
    return report_path, expected


def _iso_ms(timestamp_ms: int | None) -> str | None:
    if timestamp_ms is None:
        return None
    return dt.datetime.fromtimestamp(timestamp_ms / 1000, tz=dt.timezone.utc).isoformat()


def _decimal_map_to_str(values: dict[str, Decimal]) -> dict[str, str]:
    return {key: str(value) for key, value in values.items()}


def reconcile_day(
    agg_root: Path,
    kline_dir: Path,
    symbol: str,
    day: str,
    top_n: int = 25,
) -> dict:
    report_path, expected = read_expected_daily_delta(agg_root, day, symbol)
    archive_name = f"{symbol}-aggTrades-{day}.zip"
    colocated_archive = report_path.parent / archive_name
    agg_path = colocated_archive if colocated_archive.is_file() else find_unique(agg_root, archive_name)
    kline_path = kline_dir / f"{symbol}-1m-{day}.zip"
    if not kline_path.is_file():
        raise ValueError(f"KLINE_ARCHIVE_MISSING:{day}:{symbol}")
    agg, agg_meta = read_aggtrades(agg_path, day)
    kline, kline_meta = read_1m_klines(kline_path, day)
    start_ms, _ = utc_day_bounds(day)
    minutes = [start_ms + index * 60_000 for index in range(1440)]
    mismatches, delta_sums = compare_minute_maps(agg, kline, minutes)
    expected_matches = {metric: delta_sums[metric] == expected[metric] for metric in METRICS}
    ranges = mismatch_ranges(mismatches)
    top = sorted(
        mismatches,
        key=lambda item: (abs(item["quote_volume"]), abs(item["base_volume"])),
        reverse=True,
    )[:top_n]
    for item in top:
        item["minute_utc"] = _iso_ms(item["minute_open_time_ms"])
        for metric in METRICS + ("seller_base_difference", "seller_quote_difference"):
            item[metric] = str(item[metric])
    for item in ranges:
        item["start_minute_utc"] = _iso_ms(item["start_minute_open_time_ms"])
        item["end_minute_utc"] = _iso_ms(item["end_minute_open_time_ms"])
        for metric in METRICS + ("seller_base_difference", "seller_quote_difference"):
            item[metric] = str(item[metric])
    return {
        "date_utc": day,
        "symbol": symbol,
        "status": "PER_MINUTE_MATCH" if not mismatches else (
            "DAILY_DELTA_LOCALIZED" if all(expected_matches.values()) else "REVIEW_REQUIRED"
        ),
        "aggtrades": agg_meta,
        "klines_1m": kline_meta,
        "mismatch_minute_count": len(mismatches),
        "mismatch_ranges": ranges,
        "top_mismatch_minutes": top,
        "per_minute_delta_sum": _decimal_map_to_str(delta_sums),
        "expected_daily_delta": _decimal_map_to_str(expected),
        "per_minute_sums_match_daily_report": expected_matches,
    }


def run(agg_root: Path, kline_dir: Path, symbol: str, days: list[str], output: Path) -> dict:
    results = [reconcile_day(agg_root, kline_dir, symbol, day) for day in days]
    cross_day = empty_totals()
    expected_cross_day = empty_totals()
    for result in results:
        for metric in METRICS:
            cross_day[metric] += Decimal(result["per_minute_delta_sum"][metric])
            expected_cross_day[metric] += Decimal(result["expected_daily_delta"][metric])
    cross_matches = {metric: cross_day[metric] == expected_cross_day[metric] for metric in METRICS}
    status = "PER_MINUTE_MATCH" if all(r["mismatch_minute_count"] == 0 for r in results) else (
        "DAILY_DELTA_LOCALIZED" if all(cross_matches.values()) and all(
            all(r["per_minute_sums_match_daily_report"].values()) for r in results
        ) else "REVIEW_REQUIRED"
    )
    report = {
        "schema_version": 1,
        "symbol": symbol,
        "dates_utc": days,
        "difference_convention": "daily 1m Kline minus aggTrades",
        "overall_status": status,
        "days": results,
        "cross_day_per_minute_delta_sum": _decimal_map_to_str(cross_day),
        "cross_day_expected_daily_delta_sum": _decimal_map_to_str(expected_cross_day),
        "cross_day_sums_match": cross_matches,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agg-root", type=Path, required=True)
    parser.add_argument("--kline-dir", type=Path, required=True)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--days", required=True, help="Comma-separated UTC dates")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    days = [value.strip() for value in args.days.split(",") if value.strip()]
    if not days:
        parser.error("--days must contain at least one date")
    report = run(args.agg_root, args.kline_dir, args.symbol, days, args.output)
    print(json.dumps({
        "overall_status": report["overall_status"],
        "symbol": report["symbol"],
        "dates_utc": report["dates_utc"],
        "mismatch_minute_counts": {
            item["date_utc"]: item["mismatch_minute_count"] for item in report["days"]
        },
        "cross_day_sums_match": report["cross_day_sums_match"],
        "output": str(args.output),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
