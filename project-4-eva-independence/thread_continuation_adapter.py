"""Fail-closed adapter from confirmed thread state to the Bridge continuation action.

This is an isolated staging seam. It does not enqueue tasks itself and is not
wired into ActivationConsumer or the stable ten-minute activation. The caller
must provide a dispatcher for the version-2 Bridge desktop_action operation.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any, Callable

from thread_identity_state import load_confirmed_thread_state

CONTINUATION_ACTION = "continue_existing_chatgpt_thread_and_send"
MAX_DESKTOP_TEXT_CHARS = 1000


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
