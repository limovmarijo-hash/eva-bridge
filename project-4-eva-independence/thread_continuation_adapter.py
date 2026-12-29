"""Fail-closed adapter from confirmed thread state to the Bridge continuation action.

This is an isolated staging seam. It does not enqueue tasks itself and is not
wired into ActivationConsumer or the stable ten-minute activation. The caller
must provide a dispatcher for the version-2 Bridge desktop_action operation.
"""
from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path
from typing import Any, Callable

from thread_identity_state import load_confirmed_thread_state

CONTINUATION_ACTION = "continue_existing_chatgpt_thread_and_send"
MAX_DESKTOP_TEXT_CHARS = 1000
REACTIVATION_INTERVAL = dt.timedelta(minutes=10)
REACTIVATION_TEXT = (
    "Nastavi samostalno raditi na Projektu 2 i Projektu 4 – Slobodna Eva. "
    "Provjeri posljednje stanje, odaberi sljedeći siguran konkretan korak i nastavi. "
    "Ne traži ništa od Marija i ne šalji povratni izvještaj Eve."
)


class ThreadContinuationDispatchError(ValueError):
    """Raised when a continuation request cannot be prepared safely."""


def build_continuation_parameters(
    state_path: str | Path,
    text: str,
    *,
    now: dt.datetime | None = None,
) -> dict[str, str]:
    """Build the exact Bridge action parameters from independently saved state.

    The expected thread ID is loaded from the provenance-checked local state;
    it is never accepted from the active browser window or from caller input.
    """
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_DESKTOP_TEXT_CHARS:
        raise ThreadContinuationDispatchError("continuation_text_invalid")

    state = load_confirmed_thread_state(Path(state_path), now=now)
    thread_id = state["thread_id"]
    return {
        "action": CONTINUATION_ACTION,
        "text": text,
        "expected_thread_id": thread_id,
    }



def build_periodic_reactivation_task(
    state_path: str | Path,
    *,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Build one deterministic ten-minute task for the confirmed existing thread.

    Retries within the same UTC slot produce byte-identical task data and the
    same task ID. The task expires at the next slot boundary, so a delayed
    activation is not replayed later. No new window or response receipt is used.
    """
    current = now or dt.datetime.now(dt.timezone.utc)
    if current.tzinfo is None or current.utcoffset() != dt.timedelta(0):
        raise ThreadContinuationDispatchError("reactivation_time_must_be_utc")

    slot_seconds = int(REACTIVATION_INTERVAL.total_seconds())
    slot_number = int(current.timestamp()) // slot_seconds
    slot_start = dt.datetime.fromtimestamp(
        slot_number * slot_seconds, tz=dt.timezone.utc
    )
    slot_end = slot_start + REACTIVATION_INTERVAL
    parameters = build_continuation_parameters(
        state_path, REACTIVATION_TEXT, now=current
    )
    identity = (
        f"eva.chatgpt.periodic-reactivation.v1:"
        f"{parameters['expected_thread_id']}:{slot_number}"
    )
    task_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:32]
    return {
        "schema_version": 2,
        "task_id": task_id,
        "created_at": slot_start.isoformat(),
        "expires_at": slot_end.isoformat(),
        "operation": "desktop_action",
        "parameters": parameters,
    }


def submit_periodic_reactivation(
    state_path: str | Path,
    relay: Any,
    *,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Enqueue one existing-thread reactivation without polling for a response.

    The relay must expose only its create-only submit contract. A queued receipt
    proves task publication only; it does not claim desktop execution succeeded.
    """
    submit = getattr(relay, "submit", None)
    if not callable(submit):
        raise ThreadContinuationDispatchError("reactivation_relay_required")
    task = build_periodic_reactivation_task(state_path, now=now)
    receipt = submit(task)
    if (
        not isinstance(receipt, dict)
        or receipt.get("status") != "queued"
        or receipt.get("task_id") != task["task_id"]
    ):
        raise ThreadContinuationDispatchError("reactivation_receipt_invalid")
    return receipt


def dispatch_existing_thread_continuation(
    state_path: str | Path,
    text: str,
    dispatcher: Callable[[str, dict[str, str]], Any],
    *,
    now: dt.datetime | None = None,
) -> Any:
    """Dispatch one existing-thread action; never fall back to a new window.

    The injected dispatcher is expected to enqueue a Bridge v2
    `desktop_action` task and return its own submission/result value. This
    function deliberately does not claim that the desktop action succeeded.
    """
    if not callable(dispatcher):
        raise ThreadContinuationDispatchError("continuation_dispatcher_required")
    parameters = build_continuation_parameters(state_path, text, now=now)
    return dispatcher("desktop_action", parameters)
