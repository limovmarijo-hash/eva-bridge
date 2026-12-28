"""Fail-closed local persistence for an independently observed ChatGPT thread ID.

This module is an isolated contract prototype. It is not wired into the
production scheduler, activation consumer, or EVA Local Bridge.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

THREAD_ID_RE = re.compile(r"^[A-Za-z0-9_-]{16,80}$")
UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)
RESPONSE_FIELDS = {
    "schema_version", "correlation_id", "submitted_at", "captured_at", "response_text"
}
STATE_FIELDS = {
    "schema_version", "status", "thread_id", "host", "correlation_id",
    "submitted_at", "captured_at", "recorded_at", "response_sha256",
    "provenance",
}


class ThreadIdentityError(ValueError):
    """Raised when thread identity evidence is missing, ambiguous, or invalid."""


def _timestamp(value: Any, field: str) -> dt.datetime:
    if not isinstance(value, str) or not value:
        raise ThreadIdentityError("invalid_" + field)
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ThreadIdentityError("invalid_" + field) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ThreadIdentityError("timezone_required_" + field)
    return parsed.astimezone(dt.timezone.utc)


def _reject_symlink_components(path: Path) -> None:
    """Reject symlinks in the state path or any existing parent component."""
    absolute = Path(os.path.abspath(path))
    for component in (absolute, *absolute.parents):
        if component.is_symlink():
            raise ThreadIdentityError("state_path_symlink_rejected")


def _thread_from_url(observed_url: Any) -> tuple[str, str]:
    if not isinstance(observed_url, str) or len(observed_url) > 2048:
        raise ThreadIdentityError("invalid_observed_url")
    try:
        parsed = urlsplit(observed_url)
        host = (parsed.hostname or "").lower()
        port = parsed.port
    except ValueError as exc:
        raise ThreadIdentityError("invalid_observed_url") from exc
    if (
        parsed.scheme.lower() != "https"
        or host not in {"chatgpt.com", "chat.openai.com"}
        or port not in {None, 443}
        or parsed.username is not None
        or parsed.password is not None
        or "?" in observed_url
        or "#" in observed_url
        or parsed.query
        or parsed.fragment
    ):
        raise ThreadIdentityError("untrusted_chatgpt_url")
    match = re.fullmatch(r"/c/([A-Za-z0-9_-]{16,80})", parsed.path)
    if not match:
        raise ThreadIdentityError("chatgpt_thread_path_required")
    return match.group(1), host


def build_thread_identity(
    response_envelope: dict[str, Any],
    observed_url: str,
    *,
    expected_correlation_id: str,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Build identity only from a correlated, non-empty captured response and URL."""
    if not isinstance(response_envelope, dict) or set(response_envelope) != RESPONSE_FIELDS:
        raise ThreadIdentityError("invalid_response_envelope")
    if type(response_envelope.get("schema_version")) is not int or response_envelope["schema_version"] != 1:
        raise ThreadIdentityError("unsupported_response_schema")
    correlation_id = response_envelope.get("correlation_id")
    if not isinstance(correlation_id, str) or not UUID_RE.fullmatch(correlation_id):
        raise ThreadIdentityError("invalid_correlation_id")
    if not isinstance(expected_correlation_id, str) or not UUID_RE.fullmatch(expected_correlation_id):
        raise ThreadIdentityError("invalid_expected_correlation_id")
    if correlation_id != expected_correlation_id:
        raise ThreadIdentityError("response_correlation_id_mismatch")
    response_text = response_envelope.get("response_text")
    if not isinstance(response_text, str) or not response_text.strip() or len(response_text) > 30000:
        raise ThreadIdentityError("invalid_captured_response")
    submitted = _timestamp(response_envelope.get("submitted_at"), "submitted_at")
    captured = _timestamp(response_envelope.get("captured_at"), "captured_at")
    recorded = now or dt.datetime.now(dt.timezone.utc)
    if recorded.tzinfo is None or recorded.utcoffset() is None:
        raise ThreadIdentityError("timezone_required_recorded_at")
    recorded = recorded.astimezone(dt.timezone.utc)
    if captured < submitted or recorded < captured:
        raise ThreadIdentityError("response_timestamp_order_invalid")
    thread_id, host = _thread_from_url(observed_url)
    return {
        "schema_version": 1,
        "status": "response_received",
        "thread_id": thread_id,
        "host": host,
        "correlation_id": correlation_id,
        "submitted_at": submitted.isoformat(),
        "captured_at": captured.isoformat(),
        "recorded_at": recorded.isoformat(),
        "response_sha256": hashlib.sha256(response_text.encode("utf-8")).hexdigest(),
        "provenance": "correlated_ui_response_plus_active_chrome_omnibox",
    }


def _validate_state(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != STATE_FIELDS:
        raise ThreadIdentityError("invalid_thread_identity_state")
    if type(value.get("schema_version")) is not int or value["schema_version"] != 1:
        raise ThreadIdentityError("unsupported_thread_identity_schema")
    if value.get("status") != "response_received":
        raise ThreadIdentityError("thread_identity_not_confirmed")
    if not isinstance(value.get("thread_id"), str) or not THREAD_ID_RE.fullmatch(value["thread_id"]):
        raise ThreadIdentityError("invalid_thread_id")
    if value.get("host") not in {"chatgpt.com", "chat.openai.com"}:
        raise ThreadIdentityError("invalid_thread_host")
    if not isinstance(value.get("correlation_id"), str) or not UUID_RE.fullmatch(value["correlation_id"]):
        raise ThreadIdentityError("invalid_correlation_id")
    if not isinstance(value.get("response_sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", value["response_sha256"]):
        raise ThreadIdentityError("invalid_response_hash")
    if value.get("provenance") != "correlated_ui_response_plus_active_chrome_omnibox":
        raise ThreadIdentityError("invalid_thread_identity_provenance")
    submitted = _timestamp(value.get("submitted_at"), "submitted_at")
    captured = _timestamp(value.get("captured_at"), "captured_at")
    recorded = _timestamp(value.get("recorded_at"), "recorded_at")
    if captured < submitted or recorded < captured:
        raise ThreadIdentityError("response_timestamp_order_invalid")
    return dict(value)


def record_thread_identity(
    state_path: Path,
    response_envelope: dict[str, Any],
    observed_url: str,
    *,
    expected_correlation_id: str,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Atomically persist the newest confirmed thread; stale evidence cannot replace it."""
    path = Path(state_path).expanduser()
    _reject_symlink_components(path)
    record = build_thread_identity(
        response_envelope, observed_url,
        expected_correlation_id=expected_correlation_id, now=now,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    _reject_symlink_components(path)

    if path.exists():
        existing = load_thread_identity(path)
        old_captured = _timestamp(existing["captured_at"], "captured_at")
        new_captured = _timestamp(record["captured_at"], "captured_at")
        same_identity = (
            existing["thread_id"] == record["thread_id"]
            and existing["correlation_id"] == record["correlation_id"]
            and existing["response_sha256"] == record["response_sha256"]
        )
        if same_identity:
            return existing
        if new_captured < old_captured:
            raise ThreadIdentityError("stale_thread_identity_update")
        if new_captured == old_captured:
            raise ThreadIdentityError("thread_identity_timestamp_conflict")

    fd, temporary_name = tempfile.mkstemp(prefix=".eva-thread-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(record, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    finally:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
    return record


def load_thread_identity(state_path: Path) -> dict[str, Any]:
    """Read and strictly validate a previously recorded thread identity."""
    path = Path(state_path).expanduser()
    _reject_symlink_components(path)
    if not path.is_file():
        raise ThreadIdentityError("thread_identity_state_missing")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ThreadIdentityError("thread_identity_state_unreadable") from exc
    return _validate_state(value)
