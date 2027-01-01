"""Full replay of pinned Bybit Linear training archives using exact Decimal state."""
from __future__ import annotations

import hashlib
import json
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from eva_bybit_decimal_standard_replay_v1 import DecimalBookReplayError, DecimalStandardBook
from project2_linear_training_sequence_audit import CHUNK_SIZE, MAX_ARCHIVE_BYTES, archive_specs


class ReplayAuditError(ValueError):
    """The archive or event stream failed a fail-closed replay gate."""


class DuplicateJSONKeyError(ValueError):
    """A JSON object contains the same decoded key more than once."""


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJSONKeyError(key)
        result[key] = value
    return result


def _iter_jsonl_lines(stream):
    """Yield numbered lines and normalize decoding failures at the stream boundary."""
    try:
        iterator = iter(stream)
    except UnicodeDecodeError:
        raise ReplayAuditError("invalid_utf8_at_line:1") from None
    line_number = 0
    while True:
        try:
            raw = next(iterator)
        except StopIteration:
            return
        except UnicodeDecodeError:
            raise ReplayAuditError(f"invalid_utf8_at_line:{line_number + 1}") from None
        line_number += 1
        if isinstance(raw, (bytes, bytearray)):
            try:
                raw = raw.decode("utf-8")
            except UnicodeDecodeError:
                raise ReplayAuditError(f"invalid_utf8_at_line:{line_number}") from None
        yield line_number, raw


def replay_jsonl(stream, symbol: str) -> dict:
    book = DecimalStandardBook(expected_symbol=symbol, depth=200, max_levels=200)
    stats = {
        "symbol": symbol,
        "events": 0,
        "blank_lines": 0,
        "invalid_json": 0,
        "duplicate_json_keys": 0,
        "snapshots": 0,
        "deltas": 0,
        "snapshots_after_first": 0,
        "snapshot_same_u_seq_as_previous": 0,
        "applied_events": 0,
        "invalid_events": 0,
        "max_bid_levels": 0,
        "max_ask_levels": 0,
        "final_bid_levels": 0,
        "final_ask_levels": 0,
        "last_update_id": None,
        "last_sequence": None,
        "first_ts": None,
        "last_ts": None,
        "first_cts": None,
        "last_cts": None,
    }
    previous_update_id = None
    previous_sequence = None

    for line_number, raw in _iter_jsonl_lines(stream):
        if not raw.strip():
            stats["blank_lines"] += 1
            continue
        try:
            event = json.loads(raw, object_pairs_hook=_unique_json_object)
        except DuplicateJSONKeyError:
            stats["duplicate_json_keys"] += 1
            raise ReplayAuditError(f"duplicate_json_key_at_line:{line_number}") from None
        except (json.JSONDecodeError, UnicodeDecodeError):
            stats["invalid_json"] += 1
            raise ReplayAuditError(f"invalid_json_at_line:{line_number}") from None
        if not isinstance(event, dict):
            raise ReplayAuditError(f"non_object_event_at_line:{line_number}")

        event_type = event.get("type")
        stats["events"] += 1
        if event_type == "snapshot":
            stats["snapshots"] += 1
            if stats["events"] > 1:
                stats["snapshots_after_first"] += 1
                data = event.get("data")
                if isinstance(data, dict):
                    if data.get("u") == previous_update_id and data.get("seq") == previous_sequence:
                        stats["snapshot_same_u_seq_as_previous"] += 1
        elif event_type == "delta":
            stats["deltas"] += 1

        try:
            state = book.apply(event)
        except DecimalBookReplayError as exc:
            stats["invalid_events"] += 1
            raise ReplayAuditError(
                f"book_replay_rejected:{symbol}:line={line_number}:reason={str(exc)}"
            ) from None

        stats["applied_events"] += 1
        stats["max_bid_levels"] = max(stats["max_bid_levels"], len(state.bids))
        stats["max_ask_levels"] = max(stats["max_ask_levels"], len(state.asks))
        if stats["first_ts"] is None:
            stats["first_ts"] = state.ts_ms
            stats["first_cts"] = state.cts_ms
        stats["last_ts"] = state.ts_ms
        stats["last_cts"] = state.cts_ms
        stats["last_update_id"] = state.update_id
        stats["last_sequence"] = state.sequence
        previous_update_id = state.update_id
        previous_sequence = state.sequence

    if stats["events"] == 0 or stats["snapshots"] == 0:
        raise ReplayAuditError("archive_has_no_valid_snapshot")
    final_state = book.state()
    stats["final_bid_levels"] = len(final_state.bids)
    stats["final_ask_levels"] = len(final_state.asks)
    if stats["applied_events"] != stats["events"]:
        raise ReplayAuditError("not_all_events_were_applied")
    return stats


def inspect_archive(spec, *, opener=urllib.request.urlopen) -> dict:
    digest = hashlib.sha256()
    total = 0
    with tempfile.TemporaryDirectory(prefix="eva-p2-decimal-replay-") as temp:
        path = Path(temp) / "archive.zip"
        request = urllib.request.Request(
            spec["url"],
            headers={"User-Agent": "EVA-Project2-Decimal-Replay-Audit/1"},
        )
        with opener(request, timeout=180) as response, path.open("wb") as target:
            status = response.status if hasattr(response, "status") else response.getcode()
            if status != 200:
                raise ReplayAuditError(f"unexpected_http_status:{status}")
            while True:
                chunk = response.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > min(spec["expected_size"], MAX_ARCHIVE_BYTES):
                    raise ReplayAuditError("archive_download_size_limit_exceeded")
                digest.update(chunk)
                target.write(chunk)

        actual_sha = digest.hexdigest()
        if total != spec["expected_size"] or actual_sha != spec["expected_sha256"]:
            raise ReplayAuditError("archive_bytes_do_not_match_cycle255_verified_object")

        with zipfile.ZipFile(path, "r") as archive:
            members = [item for item in archive.infolist() if not item.is_dir()]
            if len(members) != 1:
                raise ReplayAuditError(f"unexpected_member_count:{len(members)}")
            with archive.open(members[0], "r") as raw:
                report = replay_jsonl(raw, spec["symbol"])

        return {
            "date": spec["date"],
            "archive_bytes": total,
            "archive_sha256": actual_sha,
            **report,
        }


def main() -> int:
    reports = []
    for spec in archive_specs():
        report = inspect_archive(spec)
        reports.append(report)
        print(json.dumps(report, sort_keys=True))
    print(f"decimal_standard_book_replay={len(reports)}/8")
    return 0 if all(
        item["events"] > 0
        and item["applied_events"] == item["events"]
        and item["invalid_json"] == 0
        and item["duplicate_json_keys"] == 0
        and item["invalid_events"] == 0
        and item["final_bid_levels"] > 0
        and item["final_ask_levels"] > 0
        for item in reports
    ) else 1


if __name__ == "__main__":
    raise SystemExit(main())
