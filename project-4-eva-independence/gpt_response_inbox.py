"""Validated local inbox for correlated GPT responses returned through the relay."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from eva_local_bridge import gpt_response_receipt_digest
from thread_identity_state import ThreadIdentityStateError, save_confirmed_thread_state


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject ambiguous JSON objects instead of silently keeping the last key."""
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            # Use JSONDecodeError so the existing malformed-receipt path
            # rejects the file without interrupting processing of other receipts.
            raise json.JSONDecodeError("duplicate object key", "", 0)
        value[key] = item
    return value


def _reject_nonstandard_json_constant(value: str) -> None:
    """Reject NaN and Infinity tokens, which are not valid JSON numbers."""
    raise json.JSONDecodeError("non-standard JSON constant", "", 0)


def _is_symlink_or_junction(path: Path) -> bool:
    """Return whether an existing path redirects through a link or junction."""
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if is_junction is not None else False


def _reject_linked_path_components(path: Path) -> None:
    """Reject traversal and symlink/junction components before inbox I/O.

    This is a defensive preflight, not a race-free filesystem sandbox.
    """
    supplied = Path(os.fspath(path))
    if os.pardir in supplied.parts:
        raise ValueError("response_inbox_path_traversal_rejected")
    absolute = Path(os.path.abspath(os.fspath(supplied)))
    current = Path(absolute.anchor)
    for component in absolute.parts[1:]:
        current = current / component
        if _is_symlink_or_junction(current):
            raise ValueError("response_inbox_path_link_rejected")


def load_pending_responses(
    inbox: Path, *, only_paths: list[Path] | None = None
) -> tuple[list[dict[str, str]], list[Path]]:
    """Load verified response receipts, optionally restricted to exact paths."""
    inbox = Path(inbox).expanduser()
    _reject_linked_path_components(inbox)
    if not inbox.is_dir():
        return [], []
    if only_paths is None:
        candidate_paths = sorted(inbox.glob("*.json"))
    else:
        candidate_paths = [Path(item) for item in only_paths]
        if any(item.parent != inbox or item.suffix.lower() != ".json" for item in candidate_paths):
            raise ValueError("response_inbox_receipt_path_invalid")
    responses: list[dict[str, str]] = []
    paths: list[Path] = []
    for path in candidate_paths:
        _reject_linked_path_components(path)
        try:
            value: Any = json.loads(
                path.read_text(encoding="utf-8"),
                object_pairs_hook=_reject_duplicate_json_keys,
                parse_constant=_reject_nonstandard_json_constant,
            )
            if not isinstance(value, dict):
                continue
            event_id = value.get("event_id")
            thread_id = value.get("thread_id")
            response_text = value.get("response_text")
            if (
                type(value.get("schema_version")) is not int
                or value.get("schema_version") not in {1, 2}
                or value.get("status") != "response_received"
                or not isinstance(event_id, str)
                or not re.fullmatch(r"[a-f0-9]{32}", event_id)
                or path.stem != event_id
                or not isinstance(thread_id, str)
                or not re.fullmatch(r"[A-Za-z0-9_-]{16,80}", thread_id)
                or not isinstance(value.get("correlation_id"), str)
                or not isinstance(value.get("response_received_at"), str)
                or not isinstance(response_text, str)
                or not response_text.strip()
                or len(response_text) > 30_000
            ):
                continue
            # Validate chronology metadata per receipt so one malformed timestamp
            # cannot abort sorting and hide otherwise valid neighboring responses.
            raw_received_at = value["response_received_at"]
            try:
                parsed_received_at = dt.datetime.fromisoformat(
                    raw_received_at.replace("Z", "+00:00")
                )
            except ValueError:
                continue
            if (
                parsed_received_at.tzinfo is None
                or parsed_received_at.utcoffset() != dt.timedelta(0)
            ):
                continue
            digest = hashlib.sha256(response_text.encode("utf-8")).hexdigest()
            if value.get("response_sha256") != digest:
                continue
            version = value["schema_version"]
            if version == 1 and "receipt_sha256" in value:
                continue
            receipt_digest = value.get("receipt_sha256")
            if version == 2 and (
                not isinstance(receipt_digest, str)
                or gpt_response_receipt_digest(value) != receipt_digest
            ):
                continue
            responses.append({
                "schema_version": value["schema_version"],
                "event_id": event_id,
                "thread_id": thread_id,
                "correlation_id": value["correlation_id"],
                "status": value["status"],
                "recorded_at": value["recorded_at"],
                "response_received_at": value["response_received_at"],
                "response_sha256": digest,
                "response_text": response_text,
                **({"receipt_sha256": receipt_digest} if version == 2 else {}),
            })
            paths.append(path)
        except (OSError, UnicodeError, json.JSONDecodeError):
            # Invalid UTF-8 files and escaped lone surrogates are malformed receipts.
            # Skip them without aborting the rest of the inbox batch.
            continue
    # Keep the batch bounded, but drain the oldest receipts first. Selecting
    # by filename can persist a newer thread-state receipt while leaving an
    # older pending receipt behind; the monotonic state store would then reject
    # that older receipt forever on the next poll.
    def receipt_time(item: tuple[dict[str, str], Path]) -> dt.datetime:
        raw = item[0]["response_received_at"]
        try:
            parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ThreadIdentityStateError("invalid_confirmation_timestamp") from exc
        if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
            raise ThreadIdentityStateError("timestamp_must_be_utc")
        return parsed.astimezone(dt.timezone.utc)

    ordered = sorted(zip(responses, paths), key=receipt_time)[:5]
    return [item[0] for item in ordered], [item[1] for item in ordered]


def acknowledge_responses(inbox: Path, paths: list[Path]) -> int:
    """Move consumed responses to a durable processed folder without deleting them."""
    inbox = Path(inbox).expanduser()
    _reject_linked_path_components(inbox)
    # Validate every in-inbox source before creating the archive directory.
    # A rejected linked receipt must leave the inbox untouched.
    processed = inbox / "processed"
    # Preserve the specific archive-directory rejection before checking children.
    if _is_symlink_or_junction(processed):
        raise ValueError("processed_response_directory_link_rejected")
    for source in paths:
        source = Path(source)
        if source.parent == inbox:
            _reject_linked_path_components(source)
            _reject_linked_path_components(processed / source.name)
    # Recheck after mkdir to catch a destination substituted during creation.
    processed.mkdir(parents=True, exist_ok=True)
    if _is_symlink_or_junction(processed):
        raise ValueError("processed_response_directory_link_rejected")
    if not processed.is_dir():
        raise ValueError("processed_response_directory_invalid")
    moved = 0
    for source in paths:
        source = Path(source)
        _reject_linked_path_components(source)
        if not source.is_file() or source.parent != inbox:
            continue
        target = processed / source.name
        _reject_linked_path_components(target)
        if target.exists():
            if target.read_bytes() != source.read_bytes():
                raise ValueError("processed_response_conflict")
            source.unlink()
        else:
            os.replace(source, target)
            moved += 1
    return moved


def persist_confirmed_thread_identity(
    inbox: Path,
    state_path: str | os.PathLike[str],
    *,
    paths: list[Path] | None = None,
    expected_responses: list[dict[str, str]] | None = None,
    now: dt.datetime | None = None,
) -> int:
    """Persist verified thread identity before acknowledging its inbox receipt.

    This is an isolated adapter; it is not called by the stable activation
    runtime. A receipt is acknowledged only after the provenance-checked state
    write succeeds. Replaying a previously saved receipt is idempotent.
    """
    if (paths is None) != (expected_responses is None):
        raise ValueError("selected receipt paths and expected responses must be supplied together")
    responses, selected_paths = load_pending_responses(inbox, only_paths=paths)
    if expected_responses is not None and responses != expected_responses:
        raise ThreadIdentityStateError("response_receipt_changed_after_load")
    if paths is not None and len(selected_paths) != len(paths):
        raise ThreadIdentityStateError("selected_response_receipt_invalid")
    if not responses:
        return 0
    # load_pending_responses already returns the bounded batch in parsed
    # chronological order. Do not re-sort the ISO strings lexically here:
    # mixed Z/+00:00 and fractional-second forms do not sort by actual time.
    for receipt in responses:
        save_confirmed_thread_state(
            state_path,
            thread_id=receipt["thread_id"],
            receipt=receipt,
            now=now,
        )
    return acknowledge_responses(inbox, selected_paths)
