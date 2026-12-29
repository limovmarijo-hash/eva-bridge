"""Compose saved-thread task building with staging relay publish/result verification.

This coordinator is an isolated library layer. It is not wired into the
ActivationConsumer, scheduler, stable ten-minute activation, or local runtime.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

from staging_relay_task_transport import StagingRelayTaskTransport
from thread_continuation_adapter import (
    ThreadContinuationError,
    build_existing_thread_task,
    validate_existing_thread_result,
)


class ThreadContinuationCoordinator:
    """Queue and verify one existing-thread continuation using immutable relay data."""

    def __init__(
        self, *, state_path: str | Path, transport: StagingRelayTaskTransport,
    ):
        self.state_path = Path(state_path)
        self.transport = transport

    def submit(
        self, text: str, *, now: dt.datetime | None = None,
        task_id: str | None = None,
    ) -> dict[str, str]:
        task = build_existing_thread_task(
            self.state_path, text, now=now, task_id=task_id,
        )
        queued = self.transport.publish_existing_thread_task(task, now=now)
        if queued.get("status") != "queued" or queued.get("task_id") != task["task_id"]:
            raise ThreadContinuationError("continuation_queue_receipt_mismatch")
        return {
            "status": "queued",
            "task_id": task["task_id"],
            "expires_at": task["expires_at"],
        }

    def poll(
        self, task_id: str, *, now: dt.datetime | None = None,
    ) -> dict[str, Any]:
        current = now or dt.datetime.now(dt.timezone.utc)
        if current.tzinfo is None or current.utcoffset() != dt.timedelta(0):
            raise ThreadContinuationError("continuation_timestamp_must_be_utc")

        # Recover expected_thread_id from the immutable task on requests-v2.
        # Never accept it from the caller or infer it from the active browser URL.
        task = self.transport.read_published_task(task_id)
        if task is None:
            return {"status": "task_not_found", "task_id": task_id}

        # An immutable result must not turn an expired task into a late success.
        expires_at = dt.datetime.fromisoformat(
            task["expires_at"].replace("Z", "+00:00"),
        )
        if current.astimezone(dt.timezone.utc) >= expires_at:
            return {"status": "failed", "task_id": task_id, "error_code": "task_expired"}

        outcome = self.transport.read_task_result(
            task_id, now=current, created_at=task["created_at"],
            expires_at=task["expires_at"],
        )
        if outcome["status"] != "completed":
            return outcome

        confirmation = validate_existing_thread_result(
            outcome["result"],
            expected_thread_id=task["parameters"]["expected_thread_id"],
        )
        return {
            "status": confirmation["status"],
            "task_id": task_id,
            "confirmation": confirmation,
        }
