"""Full-file message/schema and sequence inventory for validated training archives.

Downloads the eight pinned archives to temporary storage, verifies byte size and
SHA-256 against cycle 255, then streams every JSONL record without retaining
market data or reconstructing a tradable book.
"""
from __future__ import annotations

import hashlib
import io
import json
import tempfile
import urllib.request
import zipfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

DATES = ("2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29")
ARCHIVES = {
    ("BTCUSDT", "2026-12-26"): (142789164, "bad22e3085af51cd5559fcc7bc114e53d9b58a1e000e8856d99adc15526eed2c"),
    ("BTCUSDT", "2026-12-27"): (162955235, "77eca77addfd1be25d4a908665c23b08493e641268cfc1954ce7aec4bd6f605e"),
    ("BTCUSDT", "2026-12-28"): (201921646, "7772132f2b1faff21ad2809d7944f042e884f6f8fc9b4b61daa8273a0d3fb7f9"),
    ("BTCUSDT", "2026-12-29"): (201104995, "1c1fbeae74e82e9c9b187e1f5ecde40b4dca0fa5130f9db5d6502bbfd970aafd"),
    ("SOLUSDT", "2026-12-26"): (37197701, "1a7a7d0c8ec5bcbdd80cc0de66d73afacce372cc85db179b723256b924c2f670"),
    ("SOLUSDT", "2026-12-27"): (35786195, "2a49d65e40a1606973e370878ead5fbd92342dce8b16de181a9860123a1075e9"),
    ("SOLUSDT", "2026-12-28"): (42248707, "7fb71577076a6dabfb88bc8160b0558b02bd0309fe82c45977bd87c182183c37"),
    ("SOLUSDT", "2026-12-29"): (41021737, "c7d247d6227f5f8dbd415f7d2f49cd1fe37bed0d5777517679c4869089a02fbd"),
}
CHUNK_SIZE = 1024 * 1024
MAX_ARCHIVE_BYTES = 250_000_000


def archive_specs():
    result = []
    for symbol in ("BTCUSDT", "SOLUSDT"):
        for day in DATES:
            size, digest = ARCHIVES[(symbol, day)]
            result.append({
                "symbol": symbol,
                "date": day,
                "expected_size": size,
                "expected_sha256": digest,
                "url": (
                    f"https://quote-saver.bycsi.com/orderbook/linear/{symbol}/"
                    f"{day}_{symbol}_ob200.data.zip"
                ),
            })
    return result


def _valid_wire_level(level):
    if not isinstance(level, list) or len(level) != 2:
        return False, False
    price, size = level
    if not isinstance(price, str) or not isinstance(size, str):
        return False, False
    try:
        p = Decimal(price)
        q = Decimal(size)
    except InvalidOperation:
        return False, False
    if not p.is_finite() or p <= 0 or not q.is_finite() or q < 0:
        return False, False
    return True, q == 0


def analyze_jsonl(stream, symbol):
    stats = {
        "symbol": symbol, "records": 0, "blank_lines": 0, "invalid_json": 0,
        "non_object_events": 0, "schema_errors": 0, "topic_mismatches": 0,
        "symbol_mismatches": 0, "unknown_event_types": 0,
        "snapshots": 0, "deltas": 0, "snapshot_validation_errors": 0,
        "zero_size_delta_levels": 0, "invalid_levels": 0,
        "bid_levels_total": 0, "ask_levels_total": 0,
        "max_bid_levels": 0, "max_ask_levels": 0,
        "u_non_increasing": 0, "u_jumps_gt_one": 0,
        "seq_non_increasing": 0, "seq_jumps_gt_one": 0,
        "ts_regressions": 0, "cts_regressions": 0,
        "duplicate_consecutive_u_seq": 0,
        "snapshot_after_first": 0,
        "snapshot_following_delta": 0,
        "snapshot_reset_to_one": 0,
        "u_non_increasing_snapshot_to_delta": 0,
        "u_non_increasing_delta_to_delta": 0,
        "seq_non_increasing_snapshot_to_delta": 0,
        "seq_non_increasing_delta_to_delta": 0,
        "first_non_increasing_transition": None,
        "first_event_type": None, "last_event_type": None,
        "min_ts": None, "max_ts": None, "min_cts": None, "max_cts": None,
        "min_u": None, "max_u": None, "min_seq": None, "max_seq": None,
    }
    previous = None
    for raw in stream:
        if not raw.strip():
            stats["blank_lines"] += 1
            continue
        try:
            event = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            stats["invalid_json"] += 1
            continue
        if not isinstance(event, dict):
            stats["non_object_events"] += 1
            continue
        stats["records"] += 1
        event_type = event.get("type")
        if stats["first_event_type"] is None:
            stats["first_event_type"] = event_type
        stats["last_event_type"] = event_type
        if event_type == "snapshot":
            stats["snapshots"] += 1
        elif event_type == "delta":
            stats["deltas"] += 1
        else:
            stats["unknown_event_types"] += 1

        if event.get("topic") != f"orderbook.200.{symbol}":
            stats["topic_mismatches"] += 1
        data = event.get("data")
        if not isinstance(data, dict):
            stats["schema_errors"] += 1
            continue
        if data.get("s") != symbol:
            stats["symbol_mismatches"] += 1

        ts, cts, update_id, sequence = (event.get("ts"), event.get("cts"), data.get("u"), data.get("seq"))
        if any(type(value) is not int or value <= 0 for value in (ts, cts, update_id, sequence)):
            stats["schema_errors"] += 1
            continue

        for name, value in (("ts", ts), ("cts", cts), ("u", update_id), ("seq", sequence)):
            low_key, high_key = f"min_{name}", f"max_{name}"
            stats[low_key] = value if stats[low_key] is None else min(stats[low_key], value)
            stats[high_key] = value if stats[high_key] is None else max(stats[high_key], value)

        if previous is not None:
            u_delta = update_id - previous["u"]
            seq_delta = sequence - previous["seq"]
            if u_delta <= 0:
                stats["u_non_increasing"] += 1
                if previous["type"] == "snapshot" and event_type == "delta":
                    stats["u_non_increasing_snapshot_to_delta"] += 1
                elif previous["type"] == "delta" and event_type == "delta":
                    stats["u_non_increasing_delta_to_delta"] += 1
                if stats["first_non_increasing_transition"] is None:
                    stats["first_non_increasing_transition"] = {
                        "from_type": previous["type"], "to_type": event_type,
                        "previous_u": previous["u"], "current_u": update_id,
                        "previous_seq": previous["seq"], "current_seq": sequence,
                        "delta_u": u_delta, "delta_seq": seq_delta,
                    }
            elif u_delta > 1:
                stats["u_jumps_gt_one"] += 1
            if seq_delta <= 0:
                stats["seq_non_increasing"] += 1
                if previous["type"] == "snapshot" and event_type == "delta":
                    stats["seq_non_increasing_snapshot_to_delta"] += 1
                elif previous["type"] == "delta" and event_type == "delta":
                    stats["seq_non_increasing_delta_to_delta"] += 1
            elif seq_delta > 1:
                stats["seq_jumps_gt_one"] += 1
            if u_delta == 0 and seq_delta == 0:
                stats["duplicate_consecutive_u_seq"] += 1
            if ts < previous["ts"]:
                stats["ts_regressions"] += 1
            if cts < previous["cts"]:
                stats["cts_regressions"] += 1
        if event_type == "snapshot" and stats["records"] > 1:
            stats["snapshot_after_first"] += 1
            if previous is not None and previous["type"] == "delta":
                stats["snapshot_following_delta"] += 1
                if update_id == 1:
                    stats["snapshot_reset_to_one"] += 1
        previous = {
            "u": update_id, "seq": sequence, "ts": ts, "cts": cts,
            "type": event_type,
        }

        for side, total_key, max_key in (
            ("b", "bid_levels_total", "max_bid_levels"),
            ("a", "ask_levels_total", "max_ask_levels"),
        ):
            levels = data.get(side)
            if not isinstance(levels, list):
                stats["schema_errors"] += 1
                continue
            stats[total_key] += len(levels)
            stats[max_key] = max(stats[max_key], len(levels))
            for level in levels:
                valid, zero = _valid_wire_level(level)
                if not valid:
                    stats["invalid_levels"] += 1
                elif zero:
                    stats["zero_size_delta_levels"] += 1

        if event_type == "snapshot":
            try:
                from eva_bybit_decimal_book_v1 import DecimalBookSnapshot
                DecimalBookSnapshot.from_bybit_event(event, expected_symbol=symbol, expected_depth=200)
            except (ImportError, ValueError):
                stats["snapshot_validation_errors"] += 1

    return stats


def inspect_archive(spec, *, opener=urllib.request.urlopen):
    digest = hashlib.sha256()
    total = 0
    with tempfile.TemporaryDirectory(prefix="eva-p2-sequence-") as temp:
        path = Path(temp) / "archive.zip"
        request = urllib.request.Request(spec["url"], headers={"User-Agent": "EVA-Project2-sequence-audit/1"})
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
        actual_sha = digest.hexdigest()
        if total != spec["expected_size"] or actual_sha != spec["expected_sha256"]:
            raise ValueError("archive_bytes_do_not_match_cycle255_verified_object")
        with zipfile.ZipFile(path, "r") as archive:
            members = [item for item in archive.infolist() if not item.is_dir()]
            if len(members) != 1:
                raise ValueError(f"unexpected_member_count:{len(members)}")
            with archive.open(members[0], "r") as raw:
                text = io.TextIOWrapper(raw, encoding="utf-8")
                report = analyze_jsonl(text, spec["symbol"])
        return {
            "date": spec["date"], "archive_sha256": actual_sha,
            "archive_bytes": total, **report,
        }


def main():
    reports = []
    for spec in archive_specs():
        report = inspect_archive(spec)
        reports.append(report)
        print(json.dumps(report, sort_keys=True))
    print(f"training_archive_sequence_inventory={len(reports)}/8")
    return 0 if all(
        item["records"] > 0 and item["invalid_json"] == 0
        and item["non_object_events"] == 0 and item["schema_errors"] == 0
        and item["topic_mismatches"] == 0 and item["symbol_mismatches"] == 0
        and item["unknown_event_types"] == 0 and item["invalid_levels"] == 0
        and item["snapshot_validation_errors"] == 0
        for item in reports
    ) else 1


if __name__ == "__main__":
    raise SystemExit(main())
