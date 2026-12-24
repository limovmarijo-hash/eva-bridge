"""Durable, local-only handoff queue for supervised ChatGPT UI work."""
from __future__ import annotations
import json, os, re, time, uuid
from pathlib import Path
from typing import Any

_TASK_ID = re.compile(r"^[0-9a-f]{32}$")
_STATES = ("pending", "inflight", "completed", "failed")

def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)

class HandoffQueue:
    """Atomic filesystem queue with auditable terminal records."""
    def __init__(self, root: Path):
        self.root = Path(root).expanduser().resolve()
        for state in _STATES:
            (self.root / state).mkdir(parents=True, exist_ok=True)

    def enqueue(self, objective: str, prompt: str, *, task_id: str | None = None, mission: str | None = None, cycle: int = 0) -> str:
        if not isinstance(objective, str) or not objective.strip() or len(objective) > 1000:
            raise ValueError("objective must contain 1..1000 characters")
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 50000:
            raise ValueError("prompt must contain 1..50000 characters")
        if type(cycle) is not int or cycle < 0 or cycle > 100:
            raise ValueError("cycle must be between 0 and 100")
        if mission is not None and (not isinstance(mission, str) or not mission.strip() or len(mission) > 2000):
            raise ValueError("mission must contain 1..2000 characters")
        identifier = task_id or uuid.uuid4().hex
        self._validate_id(identifier)
        marker = "EVA-HANDOFF-" + identifier
        record = {"schema_version": 1, "request_id": identifier, "task_id": identifier,
                  "created_at": time.time(), "objective": objective.strip(), "mission": mission, "cycle": cycle, "marker": marker,
                  "prompt": prompt.strip() + "\n\nReference marker: " + marker, "attempt": 0}
        target = self.root / "pending" / (identifier + ".json")
        if any((self.root / state / target.name).exists() for state in _STATES):
            raise FileExistsError("handoff request already exists")
        _atomic_json(target, record)
        return identifier

    def claim_next(self) -> dict[str, Any] | None:
        for source in sorted((self.root / "pending").glob("*.json")):
            target = self.root / "inflight" / source.name
            try:
                os.replace(source, target)
            except FileNotFoundError:
                continue
            try:
                record = json.loads(target.read_text(encoding="utf-8"))
                if not isinstance(record, dict) or record.get("schema_version") != 1:
                    raise ValueError
            except (OSError, ValueError, json.JSONDecodeError):
                self._finish(target, "failed", {"error": "invalid_request_schema"})
                continue
            record["claimed_at"] = time.time()
            _atomic_json(target, record)
            return record
        return None

    def recover_inflight(self, *, minimum_age_seconds: int = 300) -> int:
        """Requeue stale claims; the worker must marker-check before resending."""
        if type(minimum_age_seconds) is not int or minimum_age_seconds < 30:
            raise ValueError("minimum_age_seconds must be at least 30")
        recovered, now = 0, time.time()
        for source in sorted((self.root / "inflight").glob("*.json")):
            try:
                record = json.loads(source.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            claimed = record.get("claimed_at", record.get("created_at", now))
            if isinstance(claimed, (int, float)) and now - claimed >= minimum_age_seconds:
                record["attempt"] = int(record.get("attempt", 0)) + 1
                record.pop("claimed_at", None)
                if record["attempt"] > 2:
                    self._finish(source, "failed", {"error": "retry_limit_reached"})
                else:
                    _atomic_json(self.root / "pending" / source.name, record)
                    source.unlink(missing_ok=True)
                    recovered += 1
        return recovered

    def complete(self, request_id: str, response: str) -> None:
        self._validate_id(request_id)
        if not isinstance(response, str) or not response.strip():
            raise ValueError("response must be non-empty text")
        source = self.root / "inflight" / (request_id + ".json")
        if not source.exists():
            raise FileNotFoundError("inflight request not found")
        self._finish(source, "completed", {"completed_at": time.time(), "response": response[:200000]})

    def fail(self, request_id: str, error_code: str) -> None:
        self._validate_id(request_id)
        if not isinstance(error_code, str) or not re.fullmatch(r"[a-z0-9_]{1,80}", error_code):
            raise ValueError("error_code must be a short stable identifier")
        source = self.root / "inflight" / (request_id + ".json")
        if source.exists():
            self._finish(source, "failed", {"failed_at": time.time(), "error": error_code})

    def _finish(self, source: Path, state: str, result: dict[str, Any]) -> None:
        record = json.loads(source.read_text(encoding="utf-8"))
        record["state"], record["result"] = state, result
        _atomic_json(self.root / state / source.name, record)
        source.unlink(missing_ok=True)

    @staticmethod
    def _validate_id(request_id: str) -> None:
        if not isinstance(request_id, str) or not _TASK_ID.fullmatch(request_id):
            raise ValueError("task_id must be 32 lowercase hexadecimal characters")
