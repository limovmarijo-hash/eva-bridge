"""Reconcile verified daily raw-trades archives against daily Kline archives."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

from reconcile_raw_trades_daily_kline import reconcile, write_report_exclusive

_REQUIRED = {
    "date", "symbol", "raw_zip", "raw_checksum", "kline_zip", "kline_checksum",
}
_SYMBOL_RE = re.compile(r"[A-Z0-9]{3,20}\Z")


def reconcile_manifest(manifest: Any) -> dict:
    if not isinstance(manifest, list) or not manifest:
        raise ValueError("manifest_must_be_nonempty_list")
    seen = set()
    validated = []
    for index, item in enumerate(manifest):
        if not isinstance(item, dict) or set(item) != _REQUIRED:
            raise ValueError(f"manifest_entry_{index}_schema_invalid")
        day = item["date"]
        symbol = item["symbol"]
        if not isinstance(day, str):
            raise ValueError(f"manifest_entry_{index}_date_invalid")
        try:
            parsed_day = dt.date.fromisoformat(day)
        except ValueError as exc:
            raise ValueError(f"manifest_entry_{index}_date_invalid") from exc
        if parsed_day.isoformat() != day:
            raise ValueError(f"manifest_entry_{index}_date_invalid")
        if not isinstance(symbol, str) or not _SYMBOL_RE.fullmatch(symbol):
            raise ValueError(f"manifest_entry_{index}_symbol_invalid")
        key = (day, symbol)
        if key in seen:
            raise ValueError(f"manifest_duplicate_date_symbol:{day}:{symbol}")
        seen.add(key)
        paths = {}
        for field in ("raw_zip", "raw_checksum", "kline_zip", "kline_checksum"):
            value = item[field]
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"manifest_entry_{index}_{field}_invalid")
            paths[field] = Path(value)
        validated.append((day, symbol, paths))

    # Validate the complete manifest before any archive I/O.
    results = []
    for day, symbol, paths in validated:
        result = reconcile(
            paths["raw_zip"], paths["raw_checksum"],
            paths["kline_zip"], paths["kline_checksum"],
            day,
        )
        results.append({"symbol": symbol, **result})
    return {
        "market": "Binance USD-M Futures",
        "scope": "daily raw-trades vs daily Kline",
        "pair_count": len(results),
        "overall_status": (
            "RAW_KLINE_DAILY_RECONCILED"
            if all(item.get("status") == "VOLUME_RECONCILED" for item in results)
            else "REVIEW_REQUIRED"
        ),
        "results": results,
        "interpretation": (
            "Every selected daily raw-trades archive agrees exactly with its daily Kline in "
            "base, quote, taker-buy base, taker-buy quote and trade count."
            if all(item.get("status") == "VOLUME_RECONCILED" for item in results)
            else
            "At least one daily raw-trades/Kline pair differs. Preserve the checksummed inputs "
            "and investigate the reported fields; do not infer an aggTrades-only explanation."
        ),
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    report = reconcile_manifest(manifest)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_report_exclusive(args.output, report)
    print(json.dumps({
        "overall_status": report["overall_status"],
        "pair_count": report["pair_count"],
        "output": str(args.output),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
