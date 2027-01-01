"""Download and verify Binance USD-M daily aggTrades archives.

This utility is historical/PAPER research only. It never connects to an account
or submits orders. It retains only public archives, published checksums and a
small provenance manifest.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from eva_tick_causal_flow_v4 import parse_um_aggtrade_row

BASE_URL = "https://data.binance.vision/data/futures/um/daily/aggTrades"
USER_AGENT = "EVA-Project2-Historical-Research/1.0"
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
USD_M_HEADER = [
    "agg_trade_id", "price", "quantity", "first_trade_id",
    "last_trade_id", "transact_time", "is_buyer_maker",
]


class ArchiveUnavailable(Exception):
    """The public archive or its checksum has not been published."""


def _download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            payload = response.read(MAX_ARCHIVE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise ArchiveUnavailable(url) from None
        raise
    if len(payload) > MAX_ARCHIVE_BYTES:
        raise ValueError("archive exceeds the configured size limit")
    return payload


def _checksum_value(checksum_text: str, expected_filename: str) -> str:
    parts = checksum_text.strip().split(maxsplit=1)
    if len(parts) != 2 or not re.fullmatch(r"[a-fA-F0-9]{64}", parts[0]):
        raise ValueError("invalid Binance SHA-256 checksum sidecar")
    listed_name = parts[1].strip().lstrip("*")
    if Path(listed_name).name != expected_filename:
        raise ValueError("checksum sidecar names a different archive")
    return parts[0].lower()


def validate_archive_bytes(
    archive_bytes: bytes,
    checksum_text: str,
    *,
    expected_filename: str,
    symbol: str,
    date: str,
) -> dict[str, Any]:
    """Verify checksum, ZIP integrity, exact schema, date and causal ordering."""
    expected_hash = _checksum_value(checksum_text, expected_filename)
    actual_hash = hashlib.sha256(archive_bytes).hexdigest()
    if actual_hash != expected_hash:
        raise ValueError("Binance archive SHA-256 mismatch")

    day = dt.datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
    start_ms = int(day.timestamp() * 1000)
    end_ms = start_ms + 86_400_000

    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        corrupt_member = archive.testzip()
        if corrupt_member is not None:
            raise ValueError(f"corrupt ZIP member: {corrupt_member}")
        csv_members = [
            name for name in archive.namelist()
            if name.lower().endswith(".csv") and not name.endswith("/")
        ]
        if len(csv_members) != 1:
            raise ValueError("USD-M archive must contain exactly one CSV member")
        member = csv_members[0]
        count = 0
        min_ts = max_ts = None
        first_agg_id = last_agg_id = None
        first_trade_id = last_trade_id = None
        previous_ts = previous_agg_id = previous_last_trade_id = None
        header_present = False

        with archive.open(member) as raw:
            with io.TextIOWrapper(raw, encoding="utf-8", newline="") as stream:
                for row_number, row in enumerate(csv.reader(stream), start=1):
                    if not row:
                        continue
                    if count == 0 and row and row[0] == "agg_trade_id":
                        if row != USD_M_HEADER:
                            raise ValueError("unexpected USD-M aggTrades CSV header")
                        header_present = True
                        continue
                    try:
                        trade = parse_um_aggtrade_row(row)
                    except (TypeError, ValueError) as exc:
                        raise ValueError(f"invalid USD-M row {row_number}: {exc}") from None
                    timestamp_ms = trade.ts_us // 1000
                    if not start_ms <= timestamp_ms < end_ms:
                        raise ValueError(f"row {row_number} timestamp is outside the requested UTC day")
                    if previous_ts is not None and trade.ts_us < previous_ts:
                        raise ValueError(f"row {row_number} breaks chronological timestamp order")
                    if previous_agg_id is not None and trade.agg_id <= previous_agg_id:
                        raise ValueError(f"row {row_number} does not increase aggregate trade ID")
                    if (
                        previous_last_trade_id is not None
                        and trade.first_trade_id <= previous_last_trade_id
                    ):
                        raise ValueError(f"row {row_number} overlaps the prior underlying trade-ID range")

                    if count == 0:
                        first_agg_id = trade.agg_id
                        first_trade_id = trade.first_trade_id
                    last_agg_id = trade.agg_id
                    last_trade_id = trade.last_trade_id
                    min_ts = trade.ts_us if min_ts is None else min(min_ts, trade.ts_us)
                    max_ts = trade.ts_us if max_ts is None else max(max_ts, trade.ts_us)
                    previous_ts = trade.ts_us
                    previous_agg_id = trade.agg_id
                    previous_last_trade_id = trade.last_trade_id
                    count += 1

    if count == 0:
        raise ValueError("USD-M archive contains no trade rows")
    return {
        "symbol": symbol,
        "date_utc": date,
        "market": "BINANCE_USDM",
        "schema": "aggTrades-7-columns",
        "header_present": header_present,
        "csv_member": member,
        "row_count": count,
        "archive_filename": expected_filename,
        "archive_bytes": len(archive_bytes),
        "archive_sha256": actual_hash,
        "first_timestamp_us": min_ts,
        "last_timestamp_us": max_ts,
        "first_aggregate_trade_id": first_agg_id,
        "last_aggregate_trade_id": last_agg_id,
        "first_underlying_trade_id": first_trade_id,
        "last_underlying_trade_id": last_trade_id,
    }


def acquire_common_date(
    dates: list[str],
    symbols: list[str],
    output_dir: Path,
) -> dict[str, Any]:
    """Acquire the newest candidate date available for every requested symbol."""
    for symbol in symbols:
        if not re.fullmatch(r"[A-Z0-9_]{2,30}", symbol):
            raise ValueError(f"invalid symbol: {symbol}")
    for date in dates:
        dt.datetime.strptime(date, "%Y-%m-%d")

    output_dir.mkdir(parents=True, exist_ok=True)
    attempts: list[dict[str, str]] = []

    for date in dates:
        downloaded: dict[str, tuple[bytes, bytes, dict[str, Any]]] = {}
        unavailable = None
        for symbol in symbols:
            filename = f"{symbol}-aggTrades-{date}.zip"
            base = f"{BASE_URL}/{symbol}/{filename}"
            try:
                checksum_bytes = _download(base + ".CHECKSUM")
                archive_bytes = _download(base)
            except ArchiveUnavailable:
                unavailable = symbol
                attempts.append({"date": date, "unavailable_symbol": symbol})
                break
            checksum_text = checksum_bytes.decode("utf-8")
            metadata = validate_archive_bytes(
                archive_bytes,
                checksum_text,
                expected_filename=filename,
                symbol=symbol,
                date=date,
            )
            downloaded[symbol] = (archive_bytes, checksum_bytes, metadata)

        if unavailable is not None:
            continue

        symbol_metadata = {}
        for symbol, (archive_bytes, checksum_bytes, metadata) in downloaded.items():
            destination = output_dir / date / symbol
            destination.mkdir(parents=True, exist_ok=True)
            filename = metadata["archive_filename"]
            (destination / filename).write_bytes(archive_bytes)
            (destination / (filename + ".CHECKSUM")).write_bytes(checksum_bytes)
            symbol_metadata[symbol] = metadata

        manifest = {
            "available": True,
            "date_utc": date,
            "retrieved_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": "https://data.binance.vision",
            "symbols": symbol_metadata,
            "availability_attempts": attempts,
        }
        (output_dir / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return manifest

    manifest = {
        "available": False,
        "retrieved_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "https://data.binance.vision",
        "requested_dates_utc": dates,
        "symbols": symbols,
        "availability_attempts": attempts,
        "reason": "No common date had both requested symbol archives and checksum sidecars.",
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest



def acquire_available_dates(
    dates: list[str],
    symbols: list[str],
    output_dir: Path,
) -> dict[str, Any]:
    """Acquire every candidate date available for all requested symbols.

    Each date keeps its own manifest while archives retain the existing
    date/symbol directory layout. The top-level manifest is an index only.
    """
    if len(set(dates)) != len(dates):
        raise ValueError("candidate dates must be unique")
    if not dates:
        raise ValueError("at least one candidate date is required")

    output_dir.mkdir(parents=True, exist_ok=True)
    available_dates = []
    unavailable_dates = []
    date_manifests = {}
    for date in dates:
        result = acquire_common_date([date], symbols, output_dir)
        manifest_name = f"manifest-{date}.json"
        (output_dir / manifest_name).write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\\n",
            encoding="utf-8",
        )
        date_manifests[date] = manifest_name
        if result.get("available") is True:
            available_dates.append(date)
        else:
            unavailable_dates.append(date)

    manifest = {
        "available": bool(available_dates),
        "mode": "all_common_dates",
        "requested_dates_utc": dates,
        "available_dates_utc": available_dates,
        "unavailable_dates_utc": unavailable_dates,
        "date_manifests": date_manifests,
        "retrieved_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "https://data.binance.vision",
        "symbols": symbols,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\\n",
        encoding="utf-8",
    )
    return manifest

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dates", nargs="+", required=True, help="Candidate UTC dates, newest first")
    parser.add_argument("--symbols", nargs="+", default=["BTCUSDT", "SOLUSDT"])
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/binance-usdm-aggtrades"))
    parser.add_argument(
        "--all-common-dates", action="store_true",
        help="Acquire every candidate date jointly available for all symbols",
    )
    args = parser.parse_args()
    if args.all_common_dates:
        manifest = acquire_available_dates(args.dates, args.symbols, args.output_dir)
    else:
        manifest = acquire_common_date(args.dates, args.symbols, args.output_dir)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
