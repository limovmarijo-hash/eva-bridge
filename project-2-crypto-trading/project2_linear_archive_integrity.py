"""Download and fully CRC-check only the preregistered Linear training ZIPs.

Archives live only in a temporary directory. No extraction, market analysis,
holdout access, or retained market-data files.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
import urllib.request
import zipfile
from pathlib import Path

DATES = ("2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29")
SIZES = {
    ("BTCUSDT", "2026-12-26"): 142789164,
    ("BTCUSDT", "2026-12-27"): 162955235,
    ("BTCUSDT", "2026-12-28"): 201921646,
    ("BTCUSDT", "2026-12-29"): 201104995,
    ("SOLUSDT", "2026-12-26"): 37197701,
    ("SOLUSDT", "2026-12-27"): 35786195,
    ("SOLUSDT", "2026-12-28"): 42248707,
    ("SOLUSDT", "2026-12-29"): 41021737,
}
MAX_ARCHIVE_BYTES = 250_000_000
MAX_UNCOMPRESSED_BYTES = 8_000_000_000
CHUNK_SIZE = 1024 * 1024


def archive_specs():
    return [
        {
            "symbol": symbol,
            "date": day,
            "url": (
                f"https://quote-saver.bycsi.com/orderbook/linear/{symbol}/"
                f"{day}_{symbol}_ob200.data.zip"
            ),
            "expected_size": SIZES[(symbol, day)],
        }
        for symbol in ("BTCUSDT", "SOLUSDT")
        for day in DATES
    ]


def validate_zip(path: Path) -> dict[str, object]:
    with zipfile.ZipFile(path, "r") as archive:
        members = archive.infolist()
        if not members:
            raise ValueError("archive_has_no_members")
        names = [item.filename for item in members]
        if len(names) != len(set(names)):
            raise ValueError("archive_has_duplicate_member_names")
        uncompressed = sum(item.file_size for item in members)
        if uncompressed > MAX_UNCOMPRESSED_BYTES:
            raise ValueError("archive_uncompressed_size_limit_exceeded")
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f"archive_crc_failed:{bad_member}")
        return {
            "member_count": len(members),
            "uncompressed_bytes": uncompressed,
            "members": [
                {
                    "name": item.filename,
                    "compressed_bytes": item.compress_size,
                    "uncompressed_bytes": item.file_size,
                    "crc32": f"{item.CRC:08x}",
                }
                for item in members
            ],
        }


def download_validate_one(spec, *, opener=urllib.request.urlopen):
    digest = hashlib.sha256()
    total = 0
    with tempfile.TemporaryDirectory(prefix="eva-p2-archive-") as temp:
        path = Path(temp) / "archive.zip"
        request = urllib.request.Request(
            spec["url"],
            headers={"User-Agent": "EVA-Project2-archive-integrity/1"},
        )
        with opener(request, timeout=180) as response, path.open("wb") as target:
            status = response.status if hasattr(response, "status") else response.getcode()
            if status != 200:
                raise RuntimeError(f"unexpected_http_status:{status}")
            while True:
                chunk = response.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > min(spec["expected_size"], MAX_ARCHIVE_BYTES):
                    raise ValueError("archive_download_size_limit_exceeded")
                digest.update(chunk)
                target.write(chunk)
        if total != spec["expected_size"]:
            raise ValueError(f"archive_size_mismatch:{total}:{spec['expected_size']}")
        report = validate_zip(path)
        return {
            "symbol": spec["symbol"],
            "date": spec["date"],
            "url": spec["url"],
            "downloaded_bytes": total,
            "sha256": digest.hexdigest(),
            **report,
        }


def main():
    reports = []
    for spec in archive_specs():
        report = download_validate_one(spec)
        reports.append(report)
        print(json.dumps(report, sort_keys=True))
    print(f"full_archive_crc_validation={len(reports)}/{len(archive_specs())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
