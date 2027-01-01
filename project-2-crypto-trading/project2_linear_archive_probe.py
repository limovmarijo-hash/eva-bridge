"""Bounded reachability probe for preregistered Bybit Linear training archives.

Reads at most 64 KiB from each HTTP response. It does not retain archive bytes,
compute checksums, parse rows, or perform market analysis.
"""
from __future__ import annotations

import urllib.error
import urllib.request

TRAINING_DATES = ("2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29")
SYMBOLS = ("BTCUSDT", "SOLUSDT")
MAX_PREFIX_BYTES = 64 * 1024


def archive_urls():
    for symbol in SYMBOLS:
        for day in TRAINING_DATES:
            yield (
                f"https://quote-saver.bycsi.com/orderbook/linear/{symbol}/"
                f"{day}_{symbol}_ob200.data.zip"
            )


def probe_url(url: str, *, opener=urllib.request.urlopen) -> dict[str, object]:
    request = urllib.request.Request(
        url,
        headers={"Range": f"bytes=0-{MAX_PREFIX_BYTES - 1}", "User-Agent": "EVA-Project2-source-probe/1"},
        method="GET",
    )
    try:
        with opener(request, timeout=30) as response:
            status = response.status if hasattr(response, "status") else response.getcode()
            prefix = response.read(MAX_PREFIX_BYTES)
            content_range = response.headers.get("Content-Range")
            content_length = response.headers.get("Content-Length")
    except (OSError, urllib.error.URLError, TimeoutError) as exc:
        return {"url": url, "ok": False, "error": type(exc).__name__}

    ok = status in (200, 206) and prefix.startswith(b"PK")
    return {
        "url": url,
        "ok": ok,
        "http_status": status,
        "bytes_read": len(prefix),
        "content_range": content_range,
        "content_length": content_length,
        "zip_signature": prefix[:4].hex(),
    }


def main() -> int:
    results = [probe_url(url) for url in archive_urls()]
    for result in results:
        print(result)
    passed = sum(bool(result["ok"]) for result in results)
    print(f"archive_prefix_probe={passed}/{len(results)}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
