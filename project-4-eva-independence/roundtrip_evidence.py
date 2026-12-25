"""Independent evidence gate for GPT handoff round-trip claims.

This module evaluates a captured response receipt; it does not perform I/O,
launch ChatGPT, or treat a task-completed event as proof of a round trip.
"""
from __future__ import annotations

import hashlib
import re
import uuid
from typing import Any


_EVENT_ID = re.compile(r"[0-9a-f]{32}\Z")


def assess_roundtrip_evidence(
    event: dict[str, Any],
    receipt: dict[str, Any] | None,
    response_text: str | None,
    expected_correlation_id: str,
) -> tuple[bool, str]:
    """Return (verified, reason) for one event/receipt/response triple."""
    if not isinstance(event, dict):
        return False, "invalid_event"
    event_id = event.get("event_id")
    if not isinstance(event_id, str) or not _EVENT_ID.fullmatch(event_id):
        return False, "invalid_event_id"
    if event.get("event_type") != "eva.task.completed":
        return False, "wrong_event_type"
    if not isinstance(receipt, dict):
        return False, "receipt_missing"
    if receipt.get("status") != "response_received":
        return False, "response_not_received"
    if receipt.get("event_id") != event_id:
        return False, "event_id_mismatch"
    correlation_id = receipt.get("correlation_id")
    try:
        parsed = uuid.UUID(correlation_id) if isinstance(correlation_id, str) else None
    except (ValueError, AttributeError):
        parsed = None
    if parsed is None or str(parsed) != correlation_id:
        return False, "invalid_correlation_id"
    try:
        expected = uuid.UUID(expected_correlation_id)
    except (ValueError, TypeError, AttributeError):
        return False, "invalid_expected_correlation_id"
    if str(expected) != correlation_id:
        return False, "correlation_id_mismatch"
    if not isinstance(response_text, str) or not response_text.strip():
        return False, "response_missing"
    marker = "EVA_ROUNDTRIP_OK_" + event_id
    if marker not in response_text:
        return False, "correlation_marker_missing"
    expected_digest = receipt.get("response_sha256")
    actual_digest = hashlib.sha256(response_text.encode("utf-8")).hexdigest()
    if not isinstance(expected_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_digest):
        return False, "invalid_response_digest"
    if actual_digest != expected_digest:
        return False, "response_digest_mismatch"
    return True, "verified"
