"""Fail-closed local storage for a previously confirmed ChatGPT thread identity.

This module is deliberately not wired into the stable activation path. A caller
must supply a validated response-received receipt; the current active URL is
never accepted as evidence for the expected thread ID.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import stat
import tempfile
import uuid
from pathlib import Path
from typing import Any

from eva_local_bridge import gpt_response_receipt_digest

SCHEMA_VERSION = 1
MAX_STATE_BYTES = 4096
MAX_STATE_AGE = dt.timedelta(days=7)
MAX_FUTURE_SKEW = dt.timedelta(minutes=5)
_THREAD_ID_RE = re.compile(r"[A-Za-z0-9_-]{16,80}\Z")
_HEX32_RE = re.compile(r"[a-f0-9]{32}\Z")
_HEX64_RE = re.compile(r"[a-f0-9]{64}\Z")
_STATE_KEYS = {
    "schema_version",
    "thread_id",
    "confirmed_at",
    "receipt_event_id",
    "correlation_id",
    "response_sha256",
}


class ThreadIdentityStateError(ValueError):
    """Raised when stored thread identity or its provenance is invalid."""


def _is_symlink_or_junction(path: Path) -> bool:
    """Return whether an existing path component redirects through a link."""
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if is_junction is not None else False


def _reject_symlinked_parent_components(path: Path) -> None:
    """Reject existing symlink/junction ancestors without resolving through them.

    This is a defensive path preflight, not a race-free filesystem sandbox.
    Callers still need a private, access-controlled parent directory.
    """
    supplied = Path(os.fspath(path))
    # Do not normalize away ".." before inspecting components: a preceding
    # symlink/junction can make the operating system resolve ".." from a
    # different directory than lexical normalization would suggest.
    if os.pardir in supplied.parts:
        raise ThreadIdentityStateError("state_parent_path_traversal_rejected")
    absolute = Path(os.path.abspath(os.fspath(supplied)))
    parent = absolute.parent
    current = Path(parent.anchor)
    for component in parent.parts[1:]:
        current = current / component
        if _is_symlink_or_junction(current):
            raise ThreadIdentityStateError("state_parent_symlink_rejected")


def _utc_now(value: dt.datetime | None = None) -> dt.datetime:
    result = value or dt.datetime.now(dt.timezone.utc)
    if result.tzinfo is None or result.utcoffset() != dt.timedelta(0):
        raise ThreadIdentityStateError("timestamp_must_be_utc")
    return result.astimezone(dt.timezone.utc)


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject ambiguous duplicate keys in persisted thread-state JSON."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ThreadIdentityStateError("thread_state_duplicate_json_key")
        result[key] = value
    return result


def _parse_utc(value: Any) -> dt.datetime:
    if not isinstance(value, str) or not value:
        raise ThreadIdentityStateError("invalid_confirmation_timestamp")
    # RFC 3339 -00:00 means the local offset is unknown, not UTC.
    # datetime.fromisoformat() normalizes it to a zero offset, so reject it
    # explicitly at this storage boundary as the inbox parser already does.
    if value.endswith("-00:00"):
        raise ThreadIdentityStateError("timestamp_must_be_utc")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ThreadIdentityStateError("invalid_confirmation_timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
        raise ThreadIdentityStateError("timestamp_must_be_utc")
    return parsed.astimezone(dt.timezone.utc)


def _validate_thread_id(value: Any) -> str:
    if not isinstance(value, str) or not _THREAD_ID_RE.fullmatch(value):
        raise ThreadIdentityStateError("invalid_thread_id")
    return value


def _validate_receipt(receipt: Any, now: dt.datetime, expected_thread_id: str) -> tuple[str, str, str, dt.datetime]:
    if not isinstance(receipt, dict):
        raise ThreadIdentityStateError("confirmed_response_receipt_required")
    version = receipt.get("schema_version")
    if type(version) is not int or version not in {1, 2} or receipt.get("status") != "response_received":
        raise ThreadIdentityStateError("response_not_confirmed")
    if version == 1 and "receipt_sha256" in receipt:
        raise ThreadIdentityStateError("legacy_receipt_schema_mismatch")
    if version == 2:
        receipt_digest = receipt.get("receipt_sha256")
        if not isinstance(receipt_digest, str) or gpt_response_receipt_digest(receipt) != receipt_digest:
            raise ThreadIdentityStateError("receipt_hash_mismatch")
    if _validate_thread_id(receipt.get("thread_id")) != expected_thread_id:
        raise ThreadIdentityStateError("receipt_thread_id_mismatch")
    event_id = receipt.get("event_id")
    if not isinstance(event_id, str) or not _HEX32_RE.fullmatch(event_id):
        raise ThreadIdentityStateError("invalid_receipt_event_id")
    correlation_id = receipt.get("correlation_id")
    try:
        parsed_correlation = str(uuid.UUID(correlation_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ThreadIdentityStateError("invalid_receipt_correlation_id") from exc
    if parsed_correlation != correlation_id.lower():
        raise ThreadIdentityStateError("invalid_receipt_correlation_id")
    response_text = receipt.get("response_text")
    response_hash = receipt.get("response_sha256")
    if not isinstance(response_text, str) or not response_text.strip():
        raise ThreadIdentityStateError("empty_confirmed_response")
    if not isinstance(response_hash, str) or not _HEX64_RE.fullmatch(response_hash):
        raise ThreadIdentityStateError("invalid_response_hash")
    if hashlib.sha256(response_text.encode("utf-8")).hexdigest() != response_hash:
        raise ThreadIdentityStateError("response_hash_mismatch")
    confirmed_at = _parse_utc(receipt.get("response_received_at"))
    age = now - confirmed_at
    if age < -MAX_FUTURE_SKEW:
        raise ThreadIdentityStateError("confirmation_timestamp_in_future")
    if age > MAX_STATE_AGE:
        raise ThreadIdentityStateError("confirmation_receipt_stale")
    return event_id, parsed_correlation, response_hash, confirmed_at


def save_confirmed_thread_state(
    path: str | os.PathLike[str],
    *,
    thread_id: str,
    receipt: dict[str, Any],
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Atomically save a thread ID only when backed by a valid response receipt."""
    current = _utc_now(now)
    thread_id = _validate_thread_id(thread_id)
    event_id, correlation_id, response_hash, confirmed_at = _validate_receipt(receipt, current, thread_id)
    state = {
        "schema_version": SCHEMA_VERSION,
        "thread_id": thread_id,
        "confirmed_at": confirmed_at.isoformat().replace("+00:00", "Z"),
        "receipt_event_id": event_id,
        "correlation_id": correlation_id,
        "response_sha256": response_hash,
    }
    target = Path(path)
    _reject_symlinked_parent_components(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Recheck after directory creation to reduce exposure to path substitution.
    _reject_symlinked_parent_components(target)
    if _is_symlink_or_junction(target):
        raise ThreadIdentityStateError("state_path_symlink_rejected")

    # Preserve temporal monotonicity when writes are sequential. A delayed or
    # replayed older receipt must not roll the confirmed thread state backward.
    # Concurrent writers still require external serialization by the caller.
    if target.exists():
        try:
            previous = load_confirmed_thread_state(target, now=current)
        except ThreadIdentityStateError as exc:
            if str(exc) != "thread_state_stale":
                raise
        else:
            if previous["receipt_event_id"] == event_id:
                if previous == state:
                    return previous.copy()
                raise ThreadIdentityStateError("receipt_event_replay_conflict")
            previous_at = _parse_utc(previous["confirmed_at"])
            if confirmed_at < previous_at:
                raise ThreadIdentityStateError("older_confirmation_cannot_replace_newer_state")
            if confirmed_at == previous_at:
                raise ThreadIdentityStateError("equal_time_confirmation_conflict")

    payload = (json.dumps(state, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if len(payload) > MAX_STATE_BYTES:
        raise ThreadIdentityStateError("state_too_large")
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent)
    )
    try:
        if os.name == "posix":
            os.chmod(temporary_name, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, target)
    except Exception:
        try:
            os.unlink(temporary_name)
        except OSError:
            pass
        raise
    return state.copy()


def load_confirmed_thread_state(
    path: str | os.PathLike[str],
    *,
    now: dt.datetime | None = None,
    max_age: dt.timedelta = MAX_STATE_AGE,
) -> dict[str, Any]:
    """Load state only if its schema, provenance fields and age remain valid."""
    current = _utc_now(now)
    if not isinstance(max_age, dt.timedelta) or max_age <= dt.timedelta(0):
        raise ThreadIdentityStateError("invalid_max_age")
    target = Path(path)
    _reject_symlinked_parent_components(target)
    if _is_symlink_or_junction(target):
        raise ThreadIdentityStateError("state_path_symlink_rejected")
    try:
        metadata = target.stat()
        if not stat.S_ISREG(metadata.st_mode):
            raise ThreadIdentityStateError("thread_state_not_regular_file")
        if metadata.st_size > MAX_STATE_BYTES:
            raise ThreadIdentityStateError("state_too_large")
        # Recheck ancestors immediately before opening the file.
        _reject_symlinked_parent_components(target)
        raw = target.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ThreadIdentityStateError("thread_state_missing") from exc
    except (OSError, UnicodeError) as exc:
        raise ThreadIdentityStateError("thread_state_unreadable") from exc
    try:
        state = json.loads(raw, object_pairs_hook=_reject_duplicate_json_keys)
    except json.JSONDecodeError as exc:
        raise ThreadIdentityStateError("thread_state_invalid_json") from exc
    if not isinstance(state, dict) or set(state) != _STATE_KEYS:
        raise ThreadIdentityStateError("thread_state_schema_mismatch")
    if type(state["schema_version"]) is not int or state["schema_version"] != SCHEMA_VERSION:
        raise ThreadIdentityStateError("unsupported_thread_state_version")
    _validate_thread_id(state["thread_id"])
    if not isinstance(state["receipt_event_id"], str) or not _HEX32_RE.fullmatch(state["receipt_event_id"]):
        raise ThreadIdentityStateError("invalid_receipt_event_id")
    try:
        parsed_correlation = str(uuid.UUID(state["correlation_id"]))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ThreadIdentityStateError("invalid_receipt_correlation_id") from exc
    if parsed_correlation != state["correlation_id"].lower():
        raise ThreadIdentityStateError("invalid_receipt_correlation_id")
    if not isinstance(state["response_sha256"], str) or not _HEX64_RE.fullmatch(state["response_sha256"]):
        raise ThreadIdentityStateError("invalid_response_hash")
    confirmed_at = _parse_utc(state["confirmed_at"])
    age = current - confirmed_at
    if age < -MAX_FUTURE_SKEW:
        raise ThreadIdentityStateError("confirmation_timestamp_in_future")
    if age > max_age:
        raise ThreadIdentityStateError("thread_state_stale")
    return state.copy()
