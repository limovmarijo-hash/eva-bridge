"""Metadata-only probe for OKX historical module 1 and module 5 listings.

This tool requests public file-listing metadata only. It never follows returned
archive URLs, downloads ZIP files, opens market data, or uses credentials.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_URL = "https://www.okx.com/api/v5/public/market-data-history"
FAMILIES = ("BTC-USDT", "SOL-USDT")
MODULES = (1, 5)
FILENAME_DATE = {
    1: re.compile(r"(20\d{2}-\d{2}-\d{2})(?=\.zip$)", re.IGNORECASE),
    5: re.compile(r"(20\d{2}-\d{2}-\d{2})(?=\.tar\.gz$)", re.IGNORECASE),
}

class _DuplicateJsonKey(ValueError):
    """Raised when a JSON object contains a repeated key."""


class _InvalidJsonConstant(ValueError):
    """Raised when JSON contains a non-standard numeric constant."""


def _reject_json_constant(value):
    raise _InvalidJsonConstant("nonstandard_json_constant")


def _reject_nonfinite_json_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise _InvalidJsonConstant("nonfinite_json_number")
    return parsed

# Match the standard library's default decimal integer conversion bound across
# supported Python versions, including versions without that built-in guard.
_MAX_JSON_INTEGER_DIGITS = 4_300


def _parse_json_integer(value):
    digits = value[1:] if value.startswith("-") else value
    if len(digits) > _MAX_JSON_INTEGER_DIGITS:
        raise _InvalidJsonConstant("json_integer_too_large")
    try:
        return int(value)
    except ValueError:
        # Python may enforce a stricter process-wide conversion limit.
        raise _InvalidJsonConstant("invalid_json_integer") from None

def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateJsonKey("duplicate_json_key")
        result[key] = value
    return result


def _module_timezone(module: int) -> timezone:
    # OKX documents module 1 timestamps as UTC+8; order-book modules 4/5/6
    # use UTC. Query boundaries must represent the requested calendar dates.
    if module == 1:
        return timezone(timedelta(hours=8))
    if module == 5:
        return timezone.utc
    raise ValueError("unsupported_module")


def build_query(module: int, start_date: str, end_date: str) -> dict[str, str]:
    zone = _module_timezone(module)
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    if end < start or (end - start).days > 9:
        raise ValueError("invalid_date_range")
    begin_dt = datetime.combine(start, time.min, tzinfo=zone)
    end_dt = datetime.combine(end, time.max, tzinfo=zone)
    return {
        "module": str(module),
        "instType": "SWAP",
        "instFamilyList": ",".join(FAMILIES),
        "dateAggrType": "daily",
        "begin": str(int(begin_dt.timestamp() * 1000)),
        "end": str(int(end_dt.timestamp() * 1000)),
    }


def fetch_payload(module: int, start_date: str, end_date: str, opener=urlopen) -> dict:
    params = build_query(module, start_date, end_date)
    request = Request(
        API_URL + "?" + urlencode(params),
        headers={"User-Agent": "EVA-Project2-metadata-probe/1.0", "Accept": "application/json"},
    )
    with opener(request, timeout=30) as response:
        raw = response.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("metadata_response_too_large")
    try:
        payload = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
            parse_float=_reject_nonfinite_json_float,
            parse_int=_parse_json_integer,
        )
    except (UnicodeError, json.JSONDecodeError, _DuplicateJsonKey, _InvalidJsonConstant, RecursionError):
        raise ValueError("metadata_response_invalid") from None
    if not isinstance(payload, dict) or payload.get("code") != "0":
        raise ValueError("okx_metadata_request_failed")
    if not isinstance(payload.get("data"), list):
        raise ValueError("metadata_response_invalid")
    return payload


def _family(value) -> str | None:
    if not isinstance(value, str):
        return None
    if value in FAMILIES:
        return value
    for family in FAMILIES:
        if value == family + "-SWAP":
            return family
    return None


def _file_date(group: dict, module: int) -> str | None:
    filename_day = None
    filename = group.get("filename")
    if isinstance(filename, str):
        match = FILENAME_DATE[module].search(filename)
        if match:
            try:
                filename_day = date.fromisoformat(match.group(1)).isoformat()
            except ValueError:
                return None
        # A known archive suffix for the wrong module is contradictory evidence;
        # do not let an optional timestamp silently make that cell look valid.
        elif filename.lower().endswith((".zip", ".tar.gz")):
            return None

    # Validate every present timestamp alias. If an API payload contains both
    # the current dateTs field and the legacy dataTs field, neither may hide
    # an invalid or contradictory value in the other.
    timestamp_days = []
    zone = _module_timezone(module)
    for timestamp_key in ("dateTs", "dataTs"):
        if timestamp_key not in group:
            continue
        timestamp = group[timestamp_key]
        if isinstance(timestamp, str):
            if not timestamp.isascii() or not timestamp.isdecimal():
                return None
            # Bound textual integers as well as JSON integer tokens. A huge
            # timestamp string must not leak Python's process-dependent int limit.
            if len(timestamp) > _MAX_JSON_INTEGER_DIGITS:
                return None
            try:
                timestamp = int(timestamp)
            except (ValueError, OverflowError):
                return None
        if not isinstance(timestamp, int) or isinstance(timestamp, bool) or timestamp < 0:
            return None
        try:
            timestamp_days.append(
                datetime.fromtimestamp(timestamp / 1000, tz=zone).date().isoformat()
            )
        except (OverflowError, OSError, ValueError):
            return None

    if timestamp_days and any(day != timestamp_days[0] for day in timestamp_days[1:]):
        return None
    timestamp_day = timestamp_days[0] if timestamp_days else None
    if filename_day is not None and timestamp_day is not None and filename_day != timestamp_day:
        return None
    return filename_day if filename_day is not None else timestamp_day


def collect_listing(module: int, payload: dict, start_date: str, end_date: str) -> dict:
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    expected_days = {
        (start + timedelta(days=offset)).isoformat()
        for offset in range((end - start).days + 1)
    }
    files = []
    unparsed = []
    found_cells = set()

    for block in payload.get("data", []):
        if not isinstance(block, dict):
            continue
        details = block.get("details", [])
        if not isinstance(details, list):
            continue
        for detail in details:
            if not isinstance(detail, dict):
                continue
            family = _family(detail.get("instFamily") or detail.get("instId"))
            if family is None or detail.get("instType") != "SWAP":
                continue
            groups = detail.get("groupDetails", [])
            if not isinstance(groups, list):
                continue
            for group in groups:
                if not isinstance(group, dict):
                    continue
                filename = group.get("filename")
                day = _file_date(group, module)
                record = {
                    "module": module,
                    "family": family,
                    "date": day,
                    "filename": filename if isinstance(filename, str) else None,
                    "size_mb": group.get("sizeMB") if isinstance(group.get("sizeMB"), str) else None,
                }
                files.append(record)
                if day is None:
                    unparsed.append(record)
                elif day in expected_days:
                    found_cells.add((family, day))

    missing = [
        {"family": family, "date": day}
        for family in FAMILIES
        for day in sorted(expected_days)
        if (family, day) not in found_cells
    ]
    files.sort(key=lambda item: (item["family"], item["date"] or "", item["filename"] or ""))
    return {
        "module": module,
        "timezone": "UTC+08:00" if module == 1 else "UTC",
        "files": files,
        "missing_cells": missing,
        "unparsed_date_records": unparsed,
        "coverage_complete": not missing and not unparsed,
    }


def run_probe(start_date: str, end_date: str, opener=urlopen) -> dict:
    results = []
    for module in MODULES:
        payload = fetch_payload(module, start_date, end_date, opener=opener)
        results.append(collect_listing(module, payload, start_date, end_date))
    return {
        "schema_version": 1,
        "source": "OKX public historical market-data metadata endpoint",
        "start_date": start_date,
        "end_date": end_date,
        "families": list(FAMILIES),
        "modules": results,
        "archive_contents_downloaded": False,
        "archive_urls_followed": False,
        "market_data_calculated": False,
        "holdout_accessed": False,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", default="2026-12-26")
    parser.add_argument("--end-date", default="2026-12-29")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    try:
        report = run_probe(args.start_date, args.end_date)
        encoded = json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        if args.output:
            with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(encoded)
        else:
            sys.stdout.write(encoded)
    except (OSError, ValueError, TimeoutError):
        sys.stderr.write("OKX metadata probe failed; no archive files were downloaded.\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
