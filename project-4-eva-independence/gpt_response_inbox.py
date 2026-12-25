"""Validated local inbox for correlated GPT responses returned through the relay."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import uuid
from pathlib import Path
from typing import Any

_RECEIPT_FIELDS = {
    "schema_version", "event_id", "correlation_id", "status",
    "recorded_at", "response_received_at", "response_sha256", "response_text",
}


def _parse_aware_timestamp(value: Any) -> dt.datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(dt.timezone.utc)


def load_pending_responses(inbox: Path) -> tuple[list[dict[str, str]], list[Path]]:
    """Load only exact-schema, correlated response_received envelopes with valid time order and SHA-256."""
    inbox = Path(inbox).expanduser()
    if not inbox.is_dir():
        return [], []
    responses: list[dict[str, str]] = []
    paths: list[Path] = []
    for path in sorted(inbox.glob("*.json")):
        try:
            value: Any = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(value, dict) or set(value) != _RECEIPT_FIELDS:
                continue
            event_id = value.get("event_id")
            response_text = value.get("response_text")
            if (
                type(value.get("schema_version")) is not int
                or value["schema_version"] != 1
                or value.get("status") != "response_received"
                or not isinstance(event_id, str)
                or not re.fullmatch(r"[a-f0-9]{32}", event_id)
                or path.stem != event_id
                or not isinstance(response_text, str)
                or not response_text.strip()
                or len(response_text) > 30_000
            ):
                continue
            correlation_id = value.get("correlation_id")
            try:
                parsed_correlation = uuid.UUID(correlation_id) if isinstance(correlation_id, str) else None
            except (ValueError, AttributeError):
                parsed_correlation = None
            if parsed_correlation is None or str(parsed_correlation) != correlation_id:
                continue
            recorded = _parse_aware_timestamp(value.get("recorded_at"))
            received = _parse_aware_timestamp(value.get("response_received_at"))
            if recorded is None or received is None or recorded < received:
                continue
            digest = hashlib.sha256(response_text.encode("utf-8")).hexdigest()
            if value.get("response_sha256") != digest:
                continue
            responses.append({"event_id": event_id, "response_text": response_text})
            paths.append(path)
        except (OSError, json.JSONDecodeError):
            continue
    return responses[-5:], paths[-5:]


def acknowledge_responses(inbox: Path, paths: list[Path]) -> int:
    """Move consumed responses to a durable processed folder without deleting them."""
    inbox = Path(inbox).expanduser()
    processed = inbox / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    moved = 0
    for source in paths:
        source = Path(source)
        if not source.is_file() or source.parent != inbox:
            continue
        target = processed / source.name
        if target.exists():
            if target.read_bytes() != source.read_bytes():
                raise ValueError("processed_response_conflict")
            source.unlink()
        else:
            os.replace(source, target)
            moved += 1
    return moved
