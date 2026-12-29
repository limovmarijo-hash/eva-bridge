"""Read-only availability probe for public Bybit historical archives.

No authentication, account data, downloads, trading, or exchange writes.
Only HTTP HEAD is used; if unsupported, a one-byte Range GET is attempted.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

_SYMBOL_RE = re.compile(r"[A-Z0-9]{3,20}\\Z")


def validate_date(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("date_must_be_string")
    try:
        parsed = dt.date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("date_must_be_YYYY_MM_DD") from exc
    if parsed.isoformat() != value:
        raise ValueError("date_must_be_YYYY_MM_DD")
    return value


def validate_symbol(value: str) -> str:
    if not isinstance(value, str) or not _SYMBOL_RE.fullmatch(value):
        raise ValueError("invalid_symbol")
    return value


def build_archive_urls(symbol: str, day: str) -> list[dict[str, str]]:
    symbol = validate_symbol(symbol)
    day = validate_date(day)
    return [
        {
            "kind": "trades",
            "format": "csv.gz",
            "url": f"https://public.bybit.com/trading/{symbol}/{symbol}{day}.csv.gz",
        },
        {
            "kind": "orderbook",
            "format": "ob200.data.zip",
            "url": (
                "https://quote-saver.bycsi.com/orderbook/linear/"
                f"{symbol}/{day}_{symbol}_ob200.data.zip"
            ),
        },
    ]


def _size_from_headers(headers: Any) -> int | None:
    content_range = headers.get("Content-Range")
    if content_range and "/" in content_range:
        total = content_range.rsplit("/", 1)[1].strip()
        if total.isdigit():
            return int(total)
    length = headers.get("Content-Length")
    return int(length) if length and length.isdigit() else None


def _range_probe(url: str, timeout: float) -> dict[str, Any]:
    request = urllib.request.Request(
        url, method="GET", headers={"Range": "bytes=0-0", "User-Agent": "EVA-PAPER-data-audit/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            first_byte = response.read(1)
            status = int(response.status)
            return {
                "probe_method": "range_get",
                "http_status": status,
                "available": status in (200, 206) and bool(first_byte),
                "size_bytes": _size_from_headers(response.headers),
                "last_modified": response.headers.get("Last-Modified"),
                "range_honored": status == 206,
                "error": None,
            }
    except urllib.error.HTTPError as exc:
        return {
            "probe_method": "range_get",
            "http_status": int(exc.code),
            "available": False,
            "size_bytes": _size_from_headers(exc.headers),
            "last_modified": exc.headers.get("Last-Modified") if exc.headers else None,
            "range_honored": False,
            "error": f"http_{exc.code}",
        }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "probe_method": "range_get",
            "http_status": None,
            "available": False,
            "size_bytes": None,
            "last_modified": None,
            "range_honored": False,
            "error": f"network_error:{type(exc).__name__}:{exc}",
        }


def probe_url(url: str, timeout: float = 20.0) -> dict[str, Any]:
    request = urllib.request.Request(
        url, method="HEAD", headers={"User-Agent": "EVA-PAPER-data-audit/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = int(response.status)
            return {
                "probe_method": "head",
                "http_status": status,
                "available": status == 200,
                "size_bytes": _size_from_headers(response.headers),
                "last_modified": response.headers.get("Last-Modified"),
                "range_honored": None,
                "error": None,
            }
    except urllib.error.HTTPError as exc:
        if exc.code in (405, 501):
            return _range_probe(url, timeout)
        return {
            "probe_method": "head",
            "http_status": int(exc.code),
            "available": False,
            "size_bytes": _size_from_headers(exc.headers),
            "last_modified": exc.headers.get("Last-Modified") if exc.headers else None,
            "range_honored": None,
            "error": f"http_{exc.code}",
        }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "probe_method": "head",
            "http_status": None,
            "available": False,
            "size_bytes": None,
            "last_modified": None,
            "range_honored": None,
            "error": f"network_error:{type(exc).__name__}:{exc}",
        }


def run_probe(day: str, symbols: list[str], timeout: float = 20.0) -> dict[str, Any]:
    day = validate_date(day)
    if not isinstance(symbols, list) or not symbols:
        raise ValueError("symbols_must_be_nonempty_list")
    if not isinstance(timeout, (int, float)) or timeout <= 0 or timeout > 120:
        raise ValueError("timeout_out_of_range")
    targets = []
    for symbol in symbols:
        targets.extend(build_archive_urls(symbol, day))
    results = []
    for target in targets:
        result = dict(target)
        result.update(probe_url(target["url"], float(timeout)))
        results.append(result)
    available = sum(bool(item["available"]) for item in results)
    overall = "AVAILABLE" if available == len(results) else "PARTIAL" if available else "UNAVAILABLE"
    return {
        "schema_version": 1,
        "date_utc": day,
        "symbols": symbols,
        "probe_scope": "HTTP HEAD; fallback GET Range bytes=0-0 only",
        "downloaded_archive_bytes": 0,
        "overall_status": overall,
        "available_count": available,
        "target_count": len(results),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default="2026-12-20")
    parser.add_argument("--symbols", nargs="+", default=["BTCUSDT", "SOLUSDT"])
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = run_probe(args.date, args.symbols, args.timeout)
    report["checked_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\\n"
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\\n") as stream:
            stream.write(rendered)
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
