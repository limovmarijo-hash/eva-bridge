"""Reconcile a checksum-verified Binance USD-M raw-trades day against its 1d Kline.

The parser streams the raw-trades CSV and compares base/quote and taker-buy
volumes plus trade count. It is read-only with respect to source archives.
"""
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
from decimal import Context, Decimal, InvalidOperation, MAX_EMAX, MIN_EMIN, localcontext
from pathlib import Path
from typing import Any

RAW_HEADER = ["id", "price", "qty", "quote_qty", "time", "is_buyer_maker"]
KLINE_HEADER = [
    "open_time", "open", "high", "low", "close", "volume",
    "close_time", "quote_volume", "count", "taker_buy_volume",
    "taker_buy_quote_volume", "ignore",
]


class ArchiveValidationError(ValueError):
    """Raised when an input archive fails its integrity or schema contract."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_sha256(sidecar: Path) -> str:
    match = re.search(r"[0-9a-fA-F]{64}", sidecar.read_text(encoding="utf-8"))
    if not match:
        raise ArchiveValidationError("CHECKSUM_SIDECAR_INVALID")
    return match.group(0).lower()


def verified_zip_member(archive: Path, sidecar: Path, label: str) -> tuple[str, str]:
    expected = expected_sha256(sidecar)
    actual = sha256_file(archive)
    if actual != expected:
        raise ArchiveValidationError(f"{label}_CHECKSUM_MISMATCH")
    try:
        with zipfile.ZipFile(archive) as zf:
            bad_member = zf.testzip()
            if bad_member is not None:
                raise ArchiveValidationError(f"{label}_ZIP_CRC_FAIL")
            members = [name for name in zf.namelist() if not name.endswith("/")]
            if len(members) != 1:
                raise ArchiveValidationError(f"{label}_ZIP_MEMBER_COUNT")
            return members[0], actual
    except zipfile.BadZipFile as exc:
        raise ArchiveValidationError(f"{label}_ZIP_INVALID") from exc


def _archive_symbol(archive: Path, kind: str, day: str, label: str) -> str:
    """Bind an input archive filename to the requested instrument and UTC day."""
    match = re.fullmatch(
        rf"(?P<symbol>[A-Z0-9]+)-{re.escape(kind)}-(?P<day>\d{{4}}-\d{{2}}-\d{{2}})\.zip",
        archive.name,
    )
    if match is None or match.group("day") != day:
        raise ArchiveValidationError(f"{label}_ARCHIVE_IDENTITY_MISMATCH")
    return match.group("symbol")


def _decimal(value: str, field: str, row_number: int) -> Decimal:
    try:
        result = Decimal(value)
    except (InvalidOperation, TypeError) as exc:
        raise ArchiveValidationError(f"RAW_INVALID_{field}:row={row_number}") from exc
    if not result.is_finite() or result <= 0:
        raise ArchiveValidationError(f"RAW_INVALID_{field}:row={row_number}")
    return result



def _exact_precision(left: Decimal, right: Decimal) -> int:
    """Return enough significant digits for an exact finite Decimal operation."""
    min_exponent = min(left.as_tuple().exponent, right.as_tuple().exponent)
    max_adjusted = max(left.adjusted(), right.adjusted())
    return max(1, max_adjusted - min_exponent + 2)


def _add_exact(left: Decimal, right: Decimal) -> Decimal:
    """Add finite Decimals exactly without changing the process-wide context."""
    context = Context(
        prec=_exact_precision(left, right),
        Emin=MIN_EMIN,
        Emax=MAX_EMAX,
    )
    with localcontext(context):
        return left + right


def _subtract_exact(left: Decimal, right: Decimal) -> Decimal:
    """Subtract finite Decimals exactly without changing the process-wide context."""
    context = Context(
        prec=_exact_precision(left, right),
        Emin=MIN_EMIN,
        Emax=MAX_EMAX,
    )
    with localcontext(context):
        return left - right

def summarize_raw_trades(
    archive: Path, sidecar: Path, day: str, *, expected_symbol: str | None = None
) -> dict[str, Any]:
    member, archive_sha = verified_zip_member(archive, sidecar, "RAW")
    if expected_symbol is not None:
        archive_symbol = _archive_symbol(archive, "trades", day, "RAW")
        if archive_symbol != expected_symbol:
            raise ArchiveValidationError("RAW_ARCHIVE_SYMBOL_MISMATCH")
        if member != f"{expected_symbol}-trades-{day}.csv":
            raise ArchiveValidationError("RAW_ARCHIVE_MEMBER_IDENTITY_MISMATCH")
    start = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(), tzinfo=dt.timezone.utc)
    start_ms = int(start.timestamp() * 1000)
    end_ms = start_ms + 86_400_000

    count = 0
    total_base = Decimal(0)
    total_quote = Decimal(0)
    taker_buy_base = Decimal(0)
    taker_buy_quote = Decimal(0)
    first_id: int | None = None
    last_id: int | None = None
    first_time: int | None = None
    last_time: int | None = None

    with zipfile.ZipFile(archive) as zf:
        with zf.open(member) as raw:
            reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            header = next(reader, None)
            if header != RAW_HEADER:
                raise ArchiveValidationError("RAW_HEADER_MISMATCH")
            for row_number, row in enumerate(reader, start=2):
                if len(row) != 6:
                    raise ArchiveValidationError(f"RAW_COLUMN_COUNT:row={row_number}")
                try:
                    trade_id = int(row[0])
                    timestamp = int(row[4])
                except (TypeError, ValueError) as exc:
                    raise ArchiveValidationError(f"RAW_INVALID_ID_OR_TIME:row={row_number}") from exc
                if trade_id < 0:
                    raise ArchiveValidationError(f"RAW_INVALID_ID:row={row_number}")
                if last_id is not None and trade_id <= last_id:
                    raise ArchiveValidationError(f"RAW_TRADE_ID_NOT_STRICTLY_INCREASING:row={row_number}")
                if not start_ms <= timestamp < end_ms:
                    raise ArchiveValidationError(f"RAW_TIMESTAMP_OUTSIDE_UTC_DAY:row={row_number}")
                if last_time is not None and timestamp < last_time:
                    raise ArchiveValidationError(f"RAW_TIMESTAMP_NOT_MONOTONIC:row={row_number}")

                price = _decimal(row[1], "PRICE", row_number)
                quantity = _decimal(row[2], "QUANTITY", row_number)
                quote_quantity = _decimal(row[3], "QUOTE_QUANTITY", row_number)
                maker = row[5].strip().lower()
                if maker not in ("true", "false"):
                    raise ArchiveValidationError(f"RAW_INVALID_MAKER_FLAG:row={row_number}")

                total_base = _add_exact(total_base, quantity)
                total_quote = _add_exact(total_quote, quote_quantity)
                # is_buyer_maker=false means the buyer was the taker.
                if maker == "false":
                    taker_buy_base = _add_exact(taker_buy_base, quantity)
                    taker_buy_quote = _add_exact(taker_buy_quote, quote_quantity)

                if first_id is None:
                    first_id = trade_id
                    first_time = timestamp
                last_id = trade_id
                last_time = timestamp
                count += 1

    if count == 0:
        raise ArchiveValidationError("RAW_ARCHIVE_HAS_NO_TRADES")
    return {
        "raw_sha256": archive_sha,
        "raw_zip_crc": "PASS",
        "raw_schema": "PASS",
        "raw_utc_day_bounds": "PASS",
        "raw_trade_ids_strictly_increasing": True,
        "raw_timestamps_monotonic": True,
        "raw_trade_count": count,
        "first_trade_id": first_id,
        "last_trade_id": last_id,
        "first_trade_time_ms": first_time,
        "last_trade_time_ms": last_time,
        "total_base_qty": total_base,
        "total_quote_qty": total_quote,
        "taker_buy_base_qty": taker_buy_base,
        "taker_buy_quote_qty": taker_buy_quote,
    }


def read_daily_kline(
    archive: Path, sidecar: Path, day: str, *, expected_symbol: str | None = None
) -> dict[str, Any]:
    member, archive_sha = verified_zip_member(archive, sidecar, "KLINE")
    if expected_symbol is not None:
        archive_symbol = _archive_symbol(archive, "1d", day, "KLINE")
        if archive_symbol != expected_symbol:
            raise ArchiveValidationError("KLINE_ARCHIVE_SYMBOL_MISMATCH")
        if member != f"{expected_symbol}-1d-{day}.csv":
            raise ArchiveValidationError("KLINE_ARCHIVE_MEMBER_IDENTITY_MISMATCH")
    start = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(), tzinfo=dt.timezone.utc)
    start_ms = int(start.timestamp() * 1000)
    end_ms = start_ms + 86_400_000

    with zipfile.ZipFile(archive) as zf:
        with zf.open(member) as raw:
            rows = [row for row in csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")) if row]
    if len(rows) != 2 or rows[0] != KLINE_HEADER or len(rows[1]) != 12:
        raise ArchiveValidationError("KLINE_HEADER_OR_ROW_COUNT")
    row = rows[1]
    try:
        open_ms = int(row[0])
        close_ms = int(row[6])
        trade_count = int(row[8])
        values = {
            "total_base_qty": Decimal(row[5]),
            "total_quote_qty": Decimal(row[7]),
            "taker_buy_base_qty": Decimal(row[9]),
            "taker_buy_quote_qty": Decimal(row[10]),
        }
    except (ValueError, InvalidOperation) as exc:
        raise ArchiveValidationError("KLINE_INVALID_NUMERIC_FIELD") from exc
    if open_ms != start_ms or close_ms != end_ms - 1:
        raise ArchiveValidationError("KLINE_UTC_DAY_BOUNDS")
    if any(not value.is_finite() or value < 0 for value in values.values()) or trade_count < 0:
        raise ArchiveValidationError("KLINE_NEGATIVE_OR_NONFINITE_VALUE")
    return {
        "kline_sha256": archive_sha,
        "kline_zip_crc": "PASS",
        "kline_schema": "PASS",
        "kline_utc_day_bounds": "PASS",
        "kline_trade_count": trade_count,
        **values,
    }


def reconcile(raw_archive: Path, raw_sidecar: Path, kline_archive: Path, kline_sidecar: Path, day: str) -> dict[str, Any]:
    raw_symbol = _archive_symbol(raw_archive, "trades", day, "RAW")
    kline_symbol = _archive_symbol(kline_archive, "1d", day, "KLINE")
    if raw_symbol != kline_symbol:
        raise ArchiveValidationError("ARCHIVE_SYMBOL_MISMATCH")
    raw = summarize_raw_trades(
        raw_archive, raw_sidecar, day, expected_symbol=raw_symbol
    )
    kline = read_daily_kline(
        kline_archive, kline_sidecar, day, expected_symbol=kline_symbol
    )
    differences = {
        field: _subtract_exact(kline[field], raw[field])
        for field in ("total_base_qty", "total_quote_qty", "taker_buy_base_qty", "taker_buy_quote_qty")
    }
    count_difference = kline["kline_trade_count"] - raw["raw_trade_count"]
    exact = all(value == 0 for value in differences.values()) and count_difference == 0
    return {
        "date_utc": day,
        "market": "Binance USD-M Futures",
        **raw,
        **kline,
        "base_volume_difference": str(differences["total_base_qty"]),
        "quote_volume_difference": str(differences["total_quote_qty"]),
        "taker_buy_base_difference": str(differences["taker_buy_base_qty"]),
        "taker_buy_quote_difference": str(differences["taker_buy_quote_qty"]),
        "trade_count_difference": count_difference,
        "volume_and_count_reconciled": exact,
        "status": "VOLUME_RECONCILED" if exact else "REVIEW_REQUIRED",
        "interpretation": (
            "Raw trade totals and daily Kline agree exactly."
            if exact else
            "At least one raw-trade/Kline total differs; preserve inputs and investigate before use."
        ),
    }


def _reject_output_parent_redirects(output: Path) -> None:
    """Reject lexical traversal and existing linked parent components.

    This is a defensive preflight, not a race-free filesystem sandbox.
    """
    supplied = Path(os.fspath(output))
    if os.pardir in supplied.parts:
        raise ArchiveValidationError("OUTPUT_PARENT_PATH_TRAVERSAL_REJECTED")
    absolute = Path(os.path.abspath(os.fspath(supplied)))
    current = Path(absolute.parent.anchor)
    for component in absolute.parent.parts[1:]:
        current = current / component
        is_junction = getattr(current, "is_junction", None)
        if current.is_symlink() or (is_junction is not None and is_junction()):
            raise ArchiveValidationError("OUTPUT_PARENT_LINK_REJECTED")


def write_report_exclusive(output: Path, report: dict[str, Any]) -> None:
    """Create a report without following/replacing an existing leaf path.

    Parent path preflight rejects traversal and existing symlink/junction
    components; O_CREAT | O_EXCL atomically protects the final leaf.
    These checks do not provide race-free protection against concurrent
    replacement of parent directories.
    """
    _reject_output_parent_redirects(output)
    # Windows O_CREAT | O_EXCL does not reliably reject a dangling symlink.
    # Reject an existing linked leaf explicitly before attempting creation.
    is_junction = getattr(output, "is_junction", None)
    if output.is_symlink() or (is_junction is not None and is_junction()):
        raise FileExistsError("OUTPUT_ALREADY_EXISTS")
    payload = json.dumps(report, indent=2, default=str) + "\n"
    try:
        descriptor = os.open(
            os.fspath(output),
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
    except FileExistsError as exc:
        raise FileExistsError("OUTPUT_ALREADY_EXISTS") from exc
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconcile a verified raw-trades ZIP against a daily Kline ZIP.")
    parser.add_argument("--date", required=True, help="UTC date YYYY-MM-DD")
    parser.add_argument("--raw-zip", required=True, type=Path)
    parser.add_argument("--raw-checksum", required=True, type=Path)
    parser.add_argument("--kline-zip", required=True, type=Path)
    parser.add_argument("--kline-checksum", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    day = dt.date.fromisoformat(args.date).isoformat()
    report = reconcile(args.raw_zip, args.raw_checksum, args.kline_zip, args.kline_checksum, day)
    _reject_output_parent_redirects(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    _reject_output_parent_redirects(args.output)
    write_report_exclusive(args.output, report)
    print(json.dumps({"status": report["status"], "output": str(args.output)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
