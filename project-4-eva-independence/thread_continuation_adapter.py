"""Fail-closed builder/verifier for staged existing-thread Bridge tasks.

This module does not publish tasks, invoke the Bridge, send UI input, or alter
the stable activation path. It only derives the expected thread ID from the
provenance-checked local state and builds/verifies the strict Bridge payload.
"""
from __future__ import annotations

import datetime as dt
import re
import uuid
from pathlib import Path
from typing import Any

from thread_identity_state import load_confirmed_thread_state

_THREAD_ID_RE = re.compile(r"[A-Za-z0-9_-]{16,80}\Z")
_TASK_ID_RE = re.compile(r"[a-f0-9]{32}\Z")
_SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S+"
    r"|gh[pousr]_[A-Za-z0-9]{20,}|(?i:bearer)\s+[A-Za-z0-9._~+/-]{16,}"
)


class ThreadContinuationError(ValueError):
    """Raised when an existing-thread task cannot be safely built or verified."""


def _utc_now(value: dt.datetime | None) -> dt.datetime:
    current = value or dt.datetime.now(dt.timezone.utc)
    if current.tzinfo is None or current.utcoffset() != dt.timedelta(0):
        raise ThreadContinuationError("continuation_timestamp_must_be_utc")
    return current.astimezone(dt.timezone.utc)


def build_existing_thread_task(
    state_path: str | Path,
    text: str,
    *,
    now: dt.datetime | None = None,
    task_id: str | None = None,
) -> dict[str, Any]:
    """Build a short-lived schema-v2 task from independently confirmed state."""
    current = _utc_now(now)
    if not isinstance(text, str) or not text.strip() or len(text) > 1000:
        raise ThreadContinuationError("continuation_text_invalid")
    if _SECRET_RE.search(text):
        raise ThreadContinuationError("continuation_sensitive_text_rejected")
    identifier = uuid.uuid4().hex if task_id is None else task_id
    if not isinstance(identifier, str) or not _TASK_ID_RE.fullmatch(identifier):
        raise ThreadContinuationError("continuation_task_id_invalid")

    # The expected ID comes only from the persisted, provenance-checked state.
    # It is never inferred from the current browser URL.
    state = load_confirmed_thread_state(state_path, now=current)
    thread_id = state.get("thread_id")
    if not isinstance(thread_id, str) or not _THREAD_ID_RE.fullmatch(thread_id):
        raise ThreadContinuationError("confirmed_thread_id_invalid")

    return {
        "schema_version": 2,
        "task_id": identifier,
        "created_at": current.isoformat().replace("+00:00", "Z"),
        "expires_at": (current + dt.timedelta(minutes=5)).isoformat().replace("+00:00", "Z"),
        "operation": "desktop_action",
        "parameters": {
            "action": "continue_existing_chatgpt_thread_and_send",
            "text": text.strip(),
            "expected_thread_id": thread_id,
        },
    }


def validate_existing_thread_result(
    result: dict[str, Any],
    *,
    expected_thread_id: str,
) -> dict[str, Any]:
    """Accept only a completed send proven to remain on the expected thread/HWND."""
    if not isinstance(expected_thread_id, str) or not _THREAD_ID_RE.fullmatch(expected_thread_id):
        raise ThreadContinuationError("expected_thread_id_invalid")
    if not isinstance(result, dict):
        raise ThreadContinuationError("continuation_result_invalid")
    if result.get("action") != "continue_existing_chatgpt_thread_and_send":
        raise ThreadContinuationError("continuation_action_mismatch")
    if (
        result.get("expected_thread_id") != expected_thread_id
        or result.get("thread_id") != expected_thread_id
        or result.get("same_thread") is not True
    ):
        raise ThreadContinuationError("continuation_thread_identity_mismatch")
    if (
        result.get("completed") is not True
        or result.get("enter_sent_after_text") is not True
        or type(result.get("input_events_sent")) is not int
        or result["input_events_sent"] != 2
    ):
        raise ThreadContinuationError("continuation_send_not_confirmed")

    hwnd = result.get("target_hwnd")
    before = result.get("foreground_before_action")
    after = result.get("foreground_after_action")
    if (
        type(hwnd) is not int or hwnd <= 0
        or type(before) is not int or before != hwnd
        or type(after) is not int or after != hwnd
    ):
        raise ThreadContinuationError("continuation_window_identity_mismatch")
    return {
        "status": "same_thread_send_confirmed",
        "thread_id": expected_thread_id,
        "target_hwnd": hwnd,
        "input_events_sent": 2,
    }
