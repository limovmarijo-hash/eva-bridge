"""Validated local inbox for correlated GPT responses returned through the relay."""
from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
import datetime as dt
from pathlib import Path
from typing import Any


def load_pending_responses(inbox: Path) -> tuple[list[dict[str, str]], list[Path]]:
    """Load only response_received envelopes whose event ID and SHA-256 match."""
    inbox = Path(inbox).expanduser()
    if not inbox.is_dir():
        return [], []
    responses: list[dict[str, str]] = []
    paths: list[Path] = []
    for path in sorted(inbox.glob("*.json")):
        try:
            value: Any = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(value, dict):
                continue
            required = {
                "schema_version", "event_id", "correlation_id", "status",
                "recorded_at", "response_received_at", "response_sha256", "response_text",
            }
            event_id = value.get("event_id")
            correlation_id = value.get("correlation_id")
            response_text = value.get("response_text")
            if (
                set(value) != required
                or type(value.get("schema_version")) is not int
                or value.get("schema_version") != 1
                or value.get("status") != "response_received"
                or not isinstance(event_id, str)
                or not re.fullmatch(r"[a-f0-9]{32}", event_id)
                or path.stem != event_id
                or not isinstance(correlation_id, str)
                or str(uuid.UUID(correlation_id)) != correlation_id
                or not isinstance(response_text, str)
                or not response_text.strip()
                or len(response_text) > 30_000
            ):
                continue
            for timestamp_field in ("recorded_at", "response_received_at"):
                timestamp = value.get(timestamp_field)
                if not isinstance(timestamp, str):
                    raise ValueError("invalid_response_timestamp")
                parsed = dt.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                if parsed.tzinfo is None or parsed.utcoffset() is None:
                    raise ValueError("naive_response_timestamp")
            digest = hashlib.sha256(response_text.encode("utf-8")).hexdigest()
            if value.get("response_sha256") != digest:
                continue
            responses.append({"event_id": event_id, "response_text": response_text})
            paths.append(path)
        except (OSError, json.JSONDecodeError, ValueError, TypeError, AttributeError):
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
