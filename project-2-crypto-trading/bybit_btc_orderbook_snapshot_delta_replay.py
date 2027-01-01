"""Reconstruct a one-day Bybit BTCUSDT L2 book and compare the final snapshot.

Historical/PAPER data quality only. Raw archives are temporary and not retained.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import tempfile
import zipfile
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from bybit_btc_daily_archive_audit import DATE, SYMBOL, archive_urls, download_archive


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject ambiguous JSON objects at every nesting depth."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def _reject_nonstandard_json_constant(value: str) -> None:
    """Reject JavaScript-style NaN and Infinity tokens, which are not JSON."""
    raise ValueError("nonstandard_json_constant")


def _required_json_integer(value: Any) -> int:
    # bool is an int subclass; exchange sequence/time fields must be JSON integers.
    if type(value) is not int:
        raise ValueError("book_event_integer_field_required")
    return value


def _parse_side(rows: Any) -> dict[Decimal, Decimal]:
    if not isinstance(rows, list):
        raise ValueError("book_side_not_list")
    result: dict[Decimal, Decimal] = {}
    seen_prices: set[Decimal] = set()
    for pair in rows:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("invalid_price_size_pair")
        if not isinstance(pair[0], str) or not isinstance(pair[1], str):
            raise ValueError("price_size_string_required")
        try:
            price = Decimal(pair[0])
            size = Decimal(pair[1])
        except InvalidOperation as exc:
            raise ValueError("invalid_price_size_decimal") from exc
        if not price.is_finite() or not size.is_finite() or price <= 0 or size < 0:
            raise ValueError("non_finite_or_invalid_price_size")
        if price in seen_prices:
            raise ValueError("duplicate_orderbook_price_level")
        seen_prices.add(price)
        if size > 0:
            result[price] = size
    return result


def _top_levels(book: dict[Decimal, Decimal], side: str, depth: int) -> dict[Decimal, Decimal]:
    reverse = side == "bid"
    return dict(sorted(book.items(), key=lambda item: item[0], reverse=reverse)[:depth])


def compare_snapshot(
    replay_bids: dict[Decimal, Decimal],
    replay_asks: dict[Decimal, Decimal],
    snapshot_bids: dict[Decimal, Decimal],
    snapshot_asks: dict[Decimal, Decimal],
    depth: int = 200,
) -> dict[str, Any]:
    expected_bids = _top_levels(replay_bids, "bid", depth)
    expected_asks = _top_levels(replay_asks, "ask", depth)

    def compare_side(expected, observed):
        missing = sorted(set(observed) - set(expected))
        extra = sorted(set(expected) - set(observed))
        size_mismatch = sorted(
            price for price in set(expected) & set(observed)
            if expected[price] != observed[price]
        )
        return {
            "missing_from_replay_count": len(missing),
            "extra_in_replay_count": len(extra),
            "size_mismatch_count": len(size_mismatch),
            "sample_missing_from_replay": [str(x) for x in missing[:5]],
            "sample_extra_in_replay": [str(x) for x in extra[:5]],
            "sample_size_mismatch": [
                {"price": str(price), "replay_size": str(expected[price]),
                 "snapshot_size": str(observed[price])}
                for price in size_mismatch[:5]
            ],
            # Preserve the complete bounded difference set (at most depth
            # levels per side) so a historical mismatch can be investigated
            # without retaining or re-downloading the raw exchange archive.
            "missing_from_replay": [str(price) for price in missing],
            "extra_in_replay": [str(price) for price in extra],
            "size_mismatches": [
                {"price": str(price), "replay_size": str(expected[price]),
                 "snapshot_size": str(observed[price])}
                for price in size_mismatch
            ],
            "matches": expected == observed,
        }

    bid_result = compare_side(expected_bids, snapshot_bids)
    ask_result = compare_side(expected_asks, snapshot_asks)
    return {
        "bid": bid_result,
        "ask": ask_result,
        "matches": bid_result["matches"] and ask_result["matches"],
        "replay_bid_levels_before_trim": len(replay_bids),
        "replay_ask_levels_before_trim": len(replay_asks),
        "snapshot_bid_levels": len(snapshot_bids),
        "snapshot_ask_levels": len(snapshot_asks),
    }


def replay_orderbook_lines(lines, symbol: str = SYMBOL, depth: int = 200) -> dict[str, Any]:
    message_count = 0
    parse_errors = 0
    missing_fields = 0
    symbol_mismatches = 0
    timestamp_regressions = 0
    cts_regressions = 0
    update_id_regressions = 0
    reset_snapshots = 0
    update_id_gap_events = 0
    update_ids_skipped = 0
    sequence_regressions = 0
    snapshot_count = 0
    delta_count = 0
    delta_price_updates = 0
    zero_size_deletions = 0
    deletion_misses = 0
    invalid_top_of_book_events = 0
    message_types: Counter[str] = Counter()
    snapshot_depths = []
    snapshot_comparisons = []
    first_ts = last_ts = previous_ts = None
    first_cts = last_cts = previous_cts = None
    previous_u = previous_seq = None
    bids: dict[Decimal, Decimal] = {}
    asks: dict[Decimal, Decimal] = {}
    initialized = False
    max_book_bid_levels = 0
    max_book_ask_levels = 0

    for raw_line in lines:
        if not raw_line.strip():
            continue
        try:
            message = json.loads(
                raw_line,
                object_pairs_hook=_reject_duplicate_json_keys,
                parse_constant=_reject_nonstandard_json_constant,
            )
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
            parse_errors += 1
            continue
        if not isinstance(message, dict):
            parse_errors += 1
            continue
        message_count += 1
        message_type = message.get("type")
        message_types[str(message_type)] += 1
        if message_type not in ("snapshot", "delta"):
            parse_errors += 1
            continue
        data = message.get("data")
        if not isinstance(data, dict):
            missing_fields += 1
            continue
        message_symbol = data.get("s")
        if message_symbol is None:
            missing_fields += 1
            continue
        if message_symbol != symbol:
            symbol_mismatches += 1
            continue
        try:
            ts = _required_json_integer(message["ts"])
            cts = _required_json_integer(message["cts"])
            update_id = _required_json_integer(data["u"])
            sequence = _required_json_integer(data["seq"])
            message_bids = _parse_side(data["b"])
            message_asks = _parse_side(data["a"])
        except (KeyError, TypeError, ValueError, InvalidOperation):
            missing_fields += 1
            continue

        # A delta without a starting snapshot is not an applied book event.
        # Reject it before changing any clock, sequence, or update-ID state.
        if message_type == "delta" and not initialized:
            parse_errors += 1
            continue

        if previous_ts is not None and ts < previous_ts:
            timestamp_regressions += 1
        if previous_cts is not None and cts < previous_cts:
            cts_regressions += 1
        if previous_u is not None and message_type == "snapshot" and update_id == 1:
            # u=1 is an explicit service-restart marker, even when the prior
            # update ID was also 1; count every subsequent reset snapshot.
            reset_snapshots += 1
        elif previous_u is not None and update_id < previous_u:
            update_id_regressions += 1
        elif previous_u is not None and message_type == "delta" and update_id > previous_u + 1:
            update_id_gap_events += 1
            update_ids_skipped += update_id - previous_u - 1
        if previous_seq is not None and sequence < previous_seq:
            sequence_regressions += 1
        previous_ts, previous_cts = ts, cts
        previous_u, previous_seq = update_id, sequence
        if first_ts is None:
            first_ts = ts
        if first_cts is None:
            first_cts = cts
        last_ts, last_cts = ts, cts

        if message_type == "snapshot":
            snapshot_count += 1
            snapshot_depths.append({
                "bid_levels": len(message_bids),
                "ask_levels": len(message_asks),
                "ts": ts,
                "cts": cts,
                "update_id": update_id,
            })
            if initialized:
                snapshot_comparisons.append(
                    compare_snapshot(bids, asks, message_bids, message_asks, depth)
                )
            bids, asks = message_bids, message_asks
            initialized = True
        else:
            delta_count += 1
            delta_price_updates += len(data["b"]) + len(data["a"])
            for pair in data["b"]:
                price = Decimal(str(pair[0]))
                size = Decimal(str(pair[1]))
                if size == 0:
                    zero_size_deletions += 1
                    if bids.pop(price, None) is None:
                        deletion_misses += 1
                else:
                    bids[price] = size
            for pair in data["a"]:
                price = Decimal(str(pair[0]))
                size = Decimal(str(pair[1]))
                if size == 0:
                    zero_size_deletions += 1
                    if asks.pop(price, None) is None:
                        deletion_misses += 1
                else:
                    asks[price] = size

        if initialized and (not bids or not asks or max(bids) >= min(asks)):
            invalid_top_of_book_events += 1

        max_book_bid_levels = max(max_book_bid_levels, len(bids))
        max_book_ask_levels = max(max_book_ask_levels, len(asks))

    final_snapshot_matches = (
        bool(snapshot_comparisons)
        and snapshot_comparisons[-1]["matches"]
    )
    all_snapshot_comparisons_match = (
        bool(snapshot_comparisons)
        and all(item["matches"] for item in snapshot_comparisons)
    )
    return {
        "message_count": message_count,
        "message_types": dict(message_types),
        "parse_errors": parse_errors,
        "missing_fields": missing_fields,
        "symbol_mismatches": symbol_mismatches,
        "timestamp_regressions": timestamp_regressions,
        "cts_regressions": cts_regressions,
        "update_id_regressions": update_id_regressions,
        "reset_snapshots": reset_snapshots,
        "update_id_gap_events": update_id_gap_events,
        "update_ids_skipped": update_ids_skipped,
        "sequence_regressions": sequence_regressions,
        "snapshot_count": snapshot_count,
        "delta_count": delta_count,
        "snapshot_depths": snapshot_depths,
        "snapshot_comparisons": snapshot_comparisons,
        "final_snapshot_matches": final_snapshot_matches,
        "all_snapshot_comparisons_match": all_snapshot_comparisons_match,
        "delta_price_updates": delta_price_updates,
        "zero_size_deletions": zero_size_deletions,
        "deletion_misses": deletion_misses,
        "invalid_top_of_book_events": invalid_top_of_book_events,
        "max_book_bid_levels_before_snapshot_trim": max_book_bid_levels,
        "max_book_ask_levels_before_snapshot_trim": max_book_ask_levels,
        "first_ts": first_ts,
        "last_ts": last_ts,
        "first_cts": first_cts,
        "last_cts": last_cts,
        "zip_crc_checked": False,
    }


def replay_orderbook_archive(path: Path, symbol: str = SYMBOL, depth: int = 200) -> dict[str, Any]:
    with zipfile.ZipFile(path, "r") as archive:
        members = [item for item in archive.infolist() if not item.is_dir()]
        if len(members) != 1:
            raise ValueError(f"expected_one_orderbook_member_found_{len(members)}")
        with archive.open(members[0], "r") as raw:
            import io
            with io.TextIOWrapper(raw, encoding="utf-8") as stream:
                report = replay_orderbook_lines(stream, symbol, depth)
        report["member_name"] = members[0].filename
        report["zip_crc_checked"] = True
        return report


def book_integrity_passed(replay: dict[str, Any]) -> bool:
    """Fail closed on every integrity defect prohibited by cycle-205 pre-registration."""
    required_zero_counters = (
        "parse_errors",
        "missing_fields",
        "symbol_mismatches",
        "timestamp_regressions",
        "cts_regressions",
        "update_id_regressions",
        "reset_snapshots",
        "update_id_gap_events",
        "update_ids_skipped",
        "sequence_regressions",
        "deletion_misses",
        "invalid_top_of_book_events",
    )
    message_count = replay.get("message_count")
    snapshot_count = replay.get("snapshot_count")
    if type(message_count) is not int or message_count <= 0:
        return False
    if type(snapshot_count) is not int or snapshot_count < 2:
        return False
    if any(
        type(replay.get(name)) is not int or replay[name] != 0
        for name in required_zero_counters
    ):
        return False
    depths = replay.get("snapshot_depths")
    comparisons = replay.get("snapshot_comparisons")
    return (
        isinstance(depths, list)
        and len(depths) == snapshot_count
        and isinstance(comparisons, list)
        and len(comparisons) == snapshot_count - 1
        and replay.get("zip_crc_checked") is True
        and all(
            isinstance(item, dict)
            and type(item.get("ts")) is int
            and item["ts"] > 0
            and type(item.get("cts")) is int
            and item["cts"] > 0
            and type(item.get("update_id")) is int
            and item["update_id"] > 0
            and type(item.get("bid_levels")) is int
            and item["bid_levels"] == 200
            and type(item.get("ask_levels")) is int
            and item["ask_levels"] == 200
            for item in depths
        )
        and all(isinstance(item, dict) and item.get("matches") is True for item in comparisons)
        and replay.get("final_snapshot_matches") is True
        and replay.get("all_snapshot_comparisons_match") is True
    )


def run_replay(timeout: float = 180.0) -> dict[str, Any]:
    report: dict[str, Any] = {
        "schema_version": 1,
        "date_utc": DATE,
        "symbol": SYMBOL,
        "depth": 200,
        "scope": "one-day snapshot/delta reconstruction and next-snapshot comparison",
        "overall_status": "REVIEW_REQUIRED",
    }
    with tempfile.TemporaryDirectory(prefix="eva-bybit-btc-book-replay-") as directory:
        path = Path(directory) / "orderbook.data.zip"
        try:
            _, book_url = archive_urls(DATE)
            report["download"] = download_archive(book_url, path, timeout)
            report["replay"] = replay_orderbook_archive(path, SYMBOL, 200)
        except Exception as exc:
            report["error"] = f"{type(exc).__name__}:{exc}"

    replay = report.get("replay", {})
    ok = book_integrity_passed(replay)
    report["overall_status"] = "BOOK_REPLAY_OK" if ok else "REVIEW_REQUIRED"
    report["book_replay_passed"] = bool(ok)
    report["retained_archive_bytes"] = 0
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.timeout > 300:
        parser.error("--timeout must be >0 and <=300 seconds")
    report = run_replay(args.timeout)
    report["checked_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(rendered)
    print(rendered, end="")
    return 0 if report["overall_status"] == "BOOK_REPLAY_OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
