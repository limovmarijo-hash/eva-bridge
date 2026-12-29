"""Staging-only orchestration for confirmed existing-thread Bridge tasks.

This joins the provenance-checked thread-state adapter to the isolated v2
request/result relay. It is not connected to ActivationConsumer, the stable
Bridge queues, Task Scheduler, or the stable ten-minute activation.
"""
from __future__ import annotations

import datetime as dt
import re
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from staging_bridge_task_relay import RelayProtocolError, StagingBridgeTaskRelay
from thread_continuation_adapter import (
    CONTINUATION_ACTION,
    MAX_DESKTOP_TEXT_CHARS,
    build_continuation_parameters,
)

_TASK_ID_RE = re.compile(r"[a-f0-9]{32}\Z")
_THREAD_ID_RE = re.compile(r"[A-Za-z0-9_-]{16,80}\Z")
_TASK_KEYS = {
    "schema_version", "task_id", "created_at", "expires_at",
    "operation", "parameters",
}
_PARAMETER_KEYS = {"action", "text", "expected_thread_id"}


class ThreadContinuationRelayError(ValueError):
    """Raised when a staged continuation task is malformed or mis-correlated."""


def _utc(value: dt.datetime | None) -> dt.datetime:
    result = value or dt.datetime.now(dt.timezone.utc)
    if result.tzinfo is None or result.utcoffset() != dt.timedelta(0):
        raise ThreadContinuationRelayError("timestamp_must_be_utc")
    return result.astimezone(dt.timezone.utc)


def _iso(value: dt.datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def build_existing_thread_task(
    state_path: str | Path,
    text: str,
    *,
    task_id: str | None = None,
    ttl_seconds: int = 600,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Build a bounded immutable v2 task using only confirmed saved thread state."""
    current = _utc(now)
    if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 86_400:
        raise ThreadContinuationRelayError("invalid_task_ttl")
    selected_id = uuid.uuid4().hex if task_id is None else task_id
    if not isinstance(selected_id, str) or not _TASK_ID_RE.fullmatch(selected_id):
        raise ThreadContinuationRelayError("invalid_task_id")

    parameters = build_continuation_parameters(state_path, text, now=current)
    return {
        "schema_version": 2,
        "task_id": selected_id,
        "created_at": _iso(current),
        "expires_at": _iso(current + dt.timedelta(seconds=ttl_seconds)),
        "operation": "desktop_action",
        "parameters": parameters,
    }


def _validate_task(task: Any) -> dict[str, Any]:
    if not isinstance(task, dict) or set(task) != _TASK_KEYS:
        raise ThreadContinuationRelayError("invalid_continuation_task_schema")
    if type(task.get("schema_version")) is not int or task["schema_version"] != 2:
        raise ThreadContinuationRelayError("schema_v2_required")
    if not isinstance(task.get("task_id"), str) or not _TASK_ID_RE.fullmatch(task["task_id"]):
        raise ThreadContinuationRelayError("invalid_task_id")
    if task.get("operation") != "desktop_action":
        raise ThreadContinuationRelayError("desktop_action_required")
    parameters = task.get("parameters")
    if not isinstance(parameters, dict) or set(parameters) != _PARAMETER_KEYS:
        raise ThreadContinuationRelayError("invalid_continuation_parameters")
    if parameters.get("action") != CONTINUATION_ACTION:
        raise ThreadContinuationRelayError("existing_thread_action_required")
    text = parameters.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_DESKTOP_TEXT_CHARS:
        raise ThreadContinuationRelayError("continuation_text_invalid")
    thread_id = parameters.get("expected_thread_id")
    if not isinstance(thread_id, str) or not _THREAD_ID_RE.fullmatch(thread_id):
        raise ThreadContinuationRelayError("expected_thread_id_invalid")

    def parse(value: Any) -> dt.datetime:
        if not isinstance(value, str):
            raise ThreadContinuationRelayError("task_timestamp_invalid")
        try:
            parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ThreadContinuationRelayError("task_timestamp_invalid") from exc
        if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
            raise ThreadContinuationRelayError("timestamp_must_be_utc")
        return parsed.astimezone(dt.timezone.utc)

    created = parse(task.get("created_at"))
    expires = parse(task.get("expires_at"))
    if expires <= created or expires - created > dt.timedelta(hours=24):
        raise ThreadContinuationRelayError("task_expiry_invalid")
    return task


def _require_staging_v2_relay(relay: StagingBridgeTaskRelay) -> None:
    if (
        getattr(relay, "request_branch", None) != "requests-v2"
        or getattr(relay, "result_branch", None) != "results-v2"
    ):
        raise ThreadContinuationRelayError("requests_v2_results_v2_branches_required")
    if not callable(getattr(relay, "submit", None)) or not callable(getattr(relay, "wait_for_result", None)):
        raise ThreadContinuationRelayError("staging_relay_required")


def submit_existing_thread_task(
    relay: StagingBridgeTaskRelay,
    task: dict[str, Any],
) -> dict[str, str]:
    """Submit one immutable task only to the explicitly configured v2 branches."""
    validated = _validate_task(task)
    _require_staging_v2_relay(relay)
    try:
        receipt = relay.submit(validated)
    except RelayProtocolError:
        raise
    if (
        not isinstance(receipt, dict)
        or receipt.get("status") != "queued"
        or receipt.get("task_id") != validated["task_id"]
    ):
        raise ThreadContinuationRelayError("invalid_staging_submission_receipt")
    return receipt


def wait_for_existing_thread_result(
    relay: StagingBridgeTaskRelay,
    submission: dict[str, Any],
    *,
    timeout_seconds: float = 30,
    poll_interval: float = 1,
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Return only the relay's correlated terminal result, expiry, or timeout."""
    if (
        not isinstance(submission, dict)
        or submission.get("status") != "queued"
        or not isinstance(submission.get("task_id"), str)
        or not _TASK_ID_RE.fullmatch(submission["task_id"])
    ):
        raise ThreadContinuationRelayError("queued_submission_required")
    _require_staging_v2_relay(relay)
    waiter = relay.wait_for_result
    result = waiter(
        submission["task_id"],
        timeout_seconds=timeout_seconds,
        poll_interval=poll_interval,
        monotonic=monotonic,
        sleep=sleep,
    )
    if not isinstance(result, dict) or result.get("task_id") != submission["task_id"]:
        raise ThreadContinuationRelayError("result_task_id_mismatch")
    status = result.get("status")
    if status == "success":
        if result.get("operation") != "desktop_action" or not isinstance(result.get("result"), dict):
            raise ThreadContinuationRelayError("result_operation_mismatch")
    elif status == "error":
        if not isinstance(result.get("error_code"), str):
            raise ThreadContinuationRelayError("result_error_code_missing")
    elif status not in {"expired", "timeout"}:
        raise ThreadContinuationRelayError("non_terminal_result_status")
    return result


def dispatch_existing_thread_task(
    relay: StagingBridgeTaskRelay,
    state_path: str | Path,
    text: str,
    *,
    task_id: str | None = None,
    ttl_seconds: int = 600,
    now: dt.datetime | None = None,
    timeout_seconds: float = 30,
    poll_interval: float = 1,
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Build, enqueue and wait; never fall back to a new ChatGPT window."""
    task = build_existing_thread_task(
        state_path, text, task_id=task_id, ttl_seconds=ttl_seconds, now=now
    )
    submission = submit_existing_thread_task(relay, task)
    result = wait_for_existing_thread_result(
        relay, submission, timeout_seconds=timeout_seconds,
        poll_interval=poll_interval, monotonic=monotonic, sleep=sleep,
    )
    return {
        "task_id": task["task_id"],
        "submission_status": submission["status"],
        "result": result,
    }
