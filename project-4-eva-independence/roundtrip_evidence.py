"""Strict independent evidence gate for the GPT handoff receipt contract.

This module evaluates already-captured data only. It performs no I/O and does
not treat a task-completed event, attempted submission, or bare digest as proof.
SHA-256 checks content consistency, not receipt origin; callers must trust the
authenticated private-relay/consumer path that supplied the receipt.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import uuid
from typing import Any


_EVENT_ID = re.compile(r"[0-9a-f]{32}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_RECEIPT_FIELDS = {
    "schema_version", "event_id", "correlation_id", "status",
    "recorded_at", "response_received_at", "response_sha256", "response_text",
}


def _timestamp(value: Any) -> dt.datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(dt.timezone.utc)


def assess_roundtrip_evidence(
    event: dict[str, Any],
    receipt: dict[str, Any] | None,
    response_text: str | None,
    expected_correlation_id: str,
) -> tuple[bool, str]:
    """Return (verified, reason) for one event/receipt/response triple.

    expected_correlation_id must come from a separately trusted activation
    claim, never from the receipt being assessed.
    """
    if not isinstance(event, dict):
        return False, "invalid_event"
    event_id = event.get("event_id")
    if not isinstance(event_id, str) or not _EVENT_ID.fullmatch(event_id):
        return False, "invalid_event_id"
    if type(event.get("schema_version")) is not int or event["schema_version"] != 1:
        return False, "invalid_event_schema"
    if event.get("event_type") != "eva.task.completed":
        return False, "wrong_event_type"
    source = event.get("source")
    if not isinstance(source, dict) or source.get("project") != "Project 4":
        return False, "wrong_event_source"
    task = event.get("task")
    if not isinstance(task, dict) or task.get("status") != "completed":
        return False, "task_not_completed"
    created = _timestamp(event.get("created_at"))
    expires = _timestamp(event.get("expires_at"))
    if created is None or expires is None or expires <= created:
        return False, "invalid_event_window"

    if not isinstance(receipt, dict):
        return False, "receipt_missing"
    if set(receipt) != _RECEIPT_FIELDS:
        return False, "invalid_receipt_fields"
    if type(receipt.get("schema_version")) is not int or receipt["schema_version"] != 1:
        return False, "invalid_receipt_schema"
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
    if str(expected) != expected_correlation_id:
        return False, "invalid_expected_correlation_id"
    if str(expected) != correlation_id:
        return False, "correlation_id_mismatch"

    recorded = _timestamp(receipt.get("recorded_at"))
    received = _timestamp(receipt.get("response_received_at"))
    if recorded is None or received is None:
        return False, "invalid_receipt_timestamp"
    if received < created or received > expires or recorded < received:
        return False, "receipt_timestamp_out_of_order"

    if not isinstance(response_text, str) or not response_text.strip():
        return False, "response_missing"
    if len(response_text) > 30_000:
        return False, "response_too_large"
    if receipt.get("response_text") != response_text:
        return False, "receipt_response_mismatch"

    required_markers = (
        "EVA_ROUNDTRIP_OK_" + event_id,
        "EVA_GPT_RESPONSE_BEGIN:" + correlation_id,
        "EVA_GPT_RESPONSE_END:" + correlation_id,
    )
    if any(marker not in response_text for marker in required_markers):
        return False, "correlation_marker_missing"

    expected_digest = receipt.get("response_sha256")
    if not isinstance(expected_digest, str) or not _SHA256.fullmatch(expected_digest):
        return False, "invalid_response_digest"
    actual_digest = hashlib.sha256(response_text.encode("utf-8")).hexdigest()
    if actual_digest != expected_digest:
        return False, "response_digest_mismatch"
    return True, "verified"
