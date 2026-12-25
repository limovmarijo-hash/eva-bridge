"""Privacy-filtered, durable outbox for completed EVA development tasks."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S+"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/-]{16,}"),
)
ALLOWED_TASK_FIELDS = {"task_id", "objective", "summary", "status", "completed_steps"}


class HandoffError(ValueError):
    pass


def _safe_text(value: Any, field: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise HandoffError("invalid_" + field)
    clean = value.strip()
    if any(pattern.search(clean) for pattern in SECRET_PATTERNS):
        raise HandoffError("sensitive_content_rejected")
    return clean


def build_handoff_event(task: dict[str, Any], *, now: dt.datetime | None = None) -> dict[str, Any]:
    if not isinstance(task, dict) or set(task) - ALLOWED_TASK_FIELDS:
        raise HandoffError("invalid_task_metadata")
    task_id = task.get("task_id")
    if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", task_id):
        raise HandoffError("invalid_task_id")
    if task.get("status") != "completed":
        raise HandoffError("task_not_completed")
    steps = task.get("completed_steps")
    if type(steps) is not int or not 0 <= steps <= 1000:
        raise HandoffError("invalid_completed_steps")
    created = now or dt.datetime.now(dt.timezone.utc)
    if created.tzinfo is None:
        raise HandoffError("timestamp_must_be_timezone_aware")
    created = created.astimezone(dt.timezone.utc)
    event_id = hashlib.sha256(("eva.task.completed:" + task_id).encode("utf-8")).hexdigest()[:32]
    return {
        "schema_version": 1,
        "event_id": event_id,
        "event_type": "eva.task.completed",
        "created_at": created.isoformat(),
        "expires_at": (created + dt.timedelta(hours=24)).isoformat(),
        "task": {
            "task_id": task_id,
            "objective": _safe_text(task.get("objective"), "objective", 500),
            "summary": _safe_text(task.get("summary"), "summary", 500),
            "status": "completed",
            "completed_steps": steps,
        },
        "source": {"project": "Project 4", "component": "autonomous_loop"},
    }


def enqueue_handoff(task: dict[str, Any], outbox: Path, *, now: dt.datetime | None = None) -> str:
    if not isinstance(task, dict):
        raise HandoffError("invalid_task_metadata")
    # The autonomous loop supplies tool results and other runtime fields.
    # Copy only the approved metadata so private tool output never crosses
    # the handoff boundary; build_handoff_event remains strict.
    metadata = {field: task[field] for field in ALLOWED_TASK_FIELDS if field in task}
    objective = metadata.get("objective")
    if isinstance(objective, str) and len(objective) > 500:
        metadata["objective"] = objective[:497].rstrip() + "..."
    event = build_handoff_event(metadata, now=now)
    outbox = Path(outbox).expanduser()
    outbox.mkdir(parents=True, exist_ok=True)
    target = outbox / (event["event_id"] + ".json")
    payload = json.dumps(event, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if target.exists():
        try:
            existing = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise HandoffError("existing_event_invalid") from exc
        if (
            not isinstance(existing, dict)
            or existing.get("event_id") != event["event_id"]
            or existing.get("task") != event["task"]
        ):
            raise HandoffError("event_id_collision")
        return event["event_id"]
    fd, temporary_name = tempfile.mkstemp(prefix=".handoff-", suffix=".tmp", dir=outbox)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary_name, target)
        except FileExistsError:
            try:
                existing = json.loads(target.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise HandoffError("existing_event_invalid") from exc
            if (
                not isinstance(existing, dict)
                or existing.get("event_id") != event["event_id"]
                or existing.get("task") != event["task"]
            ):
                raise HandoffError("event_id_collision")
        return event["event_id"]
    finally:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
