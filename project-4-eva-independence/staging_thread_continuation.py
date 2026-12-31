"""Staging-only composition of confirmed thread state and the Bridge v2 relay.

This module creates an immutable desktop_action task on the relay's explicitly
configured staging request branch. A queued task is not evidence that the local
Bridge executed it or that ChatGPT received a message. It is not wired into
ActivationConsumer or the stable ten-minute activation.
"""
from __future__ import annotations

import datetime as dt
import re
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from staging_bridge_task_relay import RelayProtocolError, StagingBridgeTaskRelay
from thread_continuation_adapter import build_continuation_parameters

TASK_TTL = dt.timedelta(minutes=10)


def submit_existing_thread_continuation(
    state_path: str | Path,
    text: str,
    relay: StagingBridgeTaskRelay,
    *,
    now: dt.datetime | None = None,
    task_id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
) -> dict[str, str]:
    """Queue one continuation using only independently confirmed thread state.

    The only side effect is the relay's create-only task write to its configured
    staging request branch. The function never polls, waits, interacts with the
    desktop, or reports Bridge completion.
    """
    if not isinstance(relay, StagingBridgeTaskRelay):
        raise RelayProtocolError("staging_relay_required")
    current = now or dt.datetime.now(dt.timezone.utc)
    if not isinstance(current, dt.datetime) or current.tzinfo is None or current.utcoffset() is None:
        raise RelayProtocolError("continuation_clock_invalid")
    current = current.astimezone(dt.timezone.utc)

    try:
        generated_id = task_id_factory()
        task_id = generated_id.hex if isinstance(generated_id, uuid.UUID) else ""
    except Exception:
        raise RelayProtocolError("continuation_task_id_invalid") from None
    if not re.fullmatch(r"[a-f0-9]{32}", task_id):
        raise RelayProtocolError("continuation_task_id_invalid")

    parameters = build_continuation_parameters(state_path, text, now=current)
    task = {
        "schema_version": 2,
        "task_id": task_id,
        "created_at": current.isoformat().replace("+00:00", "Z"),
        "expires_at": (current + TASK_TTL).isoformat().replace("+00:00", "Z"),
        "operation": "desktop_action",
        "parameters": parameters,
    }
    receipt = relay.submit(task)
    if (
        not isinstance(receipt, dict)
        or receipt.get("status") != "queued"
        or receipt.get("task_id") != task_id
        or receipt.get("request_branch") != relay.request_branch
        or receipt.get("result_branch") != relay.result_branch
    ):
        raise RelayProtocolError("continuation_submission_not_queued")
    return receipt
