"""Inspect a bounded sample of real Bybit Linear archive message structure.

Downloads only the 2026-12-26 BTCUSDT and SOLUSDT training ZIPs to temporary
storage. It reads at most eight JSONL records per symbol and prints structural
metadata only; it does not calculate market metrics.
"""
from __future__ import annotations

import io
import json
import tempfile
import urllib.request
import zipfile
from pathlib import Path

SAMPLES = (
    {
        "symbol": "BTCUSDT",
        "url": "https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/2026-12-26_BTCUSDT_ob200.data.zip",
        "expected_size": 142789164,
    },
    {
        "symbol": "SOLUSDT",
        "url": "https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/2026-12-26_SOLUSDT_ob200.data.zip",
        "expected_size": 37197701,
    },
)
MAX_SAMPLE_RECORDS = 8
CHUNK_SIZE = 1024 * 1024


def summarize_event(event):
    if not isinstance(event, dict):
        raise ValueError("event_must_be_json_object")
    data = event.get("data")
    return {
        "top_level_keys": sorted(event),
        "topic_type": type(event.get("topic")).__name__,
        "event_type": event.get("type"),
        "ts_type": type(event.get("ts")).__name__,
        "cts_type": type(event.get("cts")).__name__,
        "data_type": type(data).__name__,
        "data_keys": sorted(data) if isinstance(data, dict) else [],
        "data_symbol": data.get("s") if isinstance(data, dict) else None,
        "update_id_type": type(data.get("u")).__name__ if isinstance(data, dict) else None,
        "sequence_type": type(data.get("seq")).__name__ if isinstance(data, dict) else None,
        "bid_levels": len(data.get("b", [])) if isinstance(data, dict) and isinstance(data.get("b"), list) else None,
        "ask_levels": len(data.get("a", [])) if isinstance(data, dict) and isinstance(data.get("a"), list) else None,
    }


def inspect_archive(spec, *, opener=urllib.request.urlopen):
    with tempfile.TemporaryDirectory(prefix="eva-p2-schema-") as temp:
        path = Path(temp) / "sample.zip"
        request = urllib.request.Request(spec["url"], headers={"User-Agent": "EVA-Project2-schema-probe/1"})
        total = 0
        with opener(request, timeout=180) as response, path.open("wb") as target:
            status = response.status if hasattr(response, "status") else response.getcode()
            if status != 200:
                raise RuntimeError(f"unexpected_http_status:{status}")
            while True:
                chunk = response.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > spec["expected_size"]:
                    raise ValueError("archive_exceeded_expected_size")
                target.write(chunk)
        if total != spec["expected_size"]:
            raise ValueError(f"archive_size_mismatch:{total}:{spec['expected_size']}")

        with zipfile.ZipFile(path, "r") as archive:
            members = [item for item in archive.infolist() if not item.is_dir()]
            if len(members) != 1:
                raise ValueError(f"unexpected_member_count:{len(members)}")
            records = []
            with archive.open(members[0], "r") as raw:
                text = io.TextIOWrapper(raw, encoding="utf-8")
                for line in text:
                    if not line.strip():
                        continue
                    event = json.loads(line)
                    records.append(summarize_event(event))
                    if len(records) >= MAX_SAMPLE_RECORDS:
                        break
            if not records:
                raise ValueError("no_json_records_found")
            return {
                "symbol": spec["symbol"],
                "archive_member": members[0].filename,
                "sample_records": len(records),
                "records": records,
            }


def main():
    for spec in SAMPLES:
        report = inspect_archive(spec)
        print(json.dumps(report, sort_keys=True))
    print("sample_schema_probe=2/2")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
