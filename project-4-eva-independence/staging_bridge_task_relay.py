"""Fail-closed, staging-only client for immutable EVA Bridge v2 tasks.

This module deliberately has no Git or network implementation. Callers inject
create-only and read-only Git operations, making queue isolation and protocol
behavior testable without connecting ActivationConsumer or the stable Bridge.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import time
from collections.abc import Callable
from typing import Any

from eva_local_bridge import BridgeError, parse_utc, validate_task


class RelayProtocolError(RuntimeError):
    """A relay contract violation that must never be treated as completion."""


ReadFile = Callable[[str, str], str | None]
CreateFile = Callable[[str, str, str], None]


class StagingBridgeTaskRelay:
    """Submit immutable v2 tasks and read only their correlated results.

    Branch names are explicit and the stable Bridge defaults are rejected.
    create_file must be a create-only operation (never overwrite an existing
    path); read_file must return None only for a genuinely absent path.
    """

    def __init__(
        self,
        *,
        request_branch: str,
        result_branch: str,
        read_file: ReadFile,
        create_file: CreateFile,
        now: Callable[[], dt.datetime] | None = None,
    ) -> None:
        branch_re = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,100}$")
        if (
            not isinstance(request_branch, str)
            or not isinstance(result_branch, str)
            or not branch_re.fullmatch(request_branch)
            or not branch_re.fullmatch(result_branch)
            or ".." in request_branch
            or ".." in result_branch
            or request_branch == result_branch
            or request_branch in {"main", "master", "requests", "results"}
            or result_branch in {"main", "master", "requests", "results"}
        ):
            raise RelayProtocolError("staging_branches_required")
        if not callable(read_file) or not callable(create_file):
            raise RelayProtocolError("relay_callbacks_required")
        self.request_branch = request_branch
        self.result_branch = result_branch
        self._read_file = read_file
        self._create_file = create_file
        self._now = now or (lambda: dt.datetime.now(dt.timezone.utc))

    @staticmethod
    def _canonical(value: dict[str, Any]) -> str:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"

    @staticmethod
    def _decode_object(
        raw: str, error_code: str, *, max_bytes: int | None = None
    ) -> dict[str, Any]:
        if not isinstance(raw, str):
            raise RelayProtocolError(error_code)
        if max_bytes is not None:
            try:
                raw_size = len(raw.encode("utf-8"))
            except UnicodeEncodeError:
                raise RelayProtocolError(error_code) from None
            if raw_size > max_bytes:
                raise RelayProtocolError(error_code)
        def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            value: dict[str, Any] = {}
            for key, item in pairs:
                if key in value:
                    raise RelayProtocolError(error_code)
                value[key] = item
            return value

        def reject_nonstandard_constant(value: str) -> Any:
            raise RelayProtocolError(error_code)

        # Enforce a portable nesting ceiling before invoking the platform's
        # JSON decoder. Decoder recursion limits differ across Python versions.
        depth = 0
        in_string = False
        escaped = False
        for char in raw:
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
            elif char == '"':
                in_string = True
            elif char in "[{":
                depth += 1
                if depth > 256:
                    raise RelayProtocolError(error_code)
            elif char in "]}":
                depth -= 1

        try:
            value = json.loads(
                raw,
                object_pairs_hook=reject_duplicate_keys,
                parse_constant=reject_nonstandard_constant,
            )
        except (json.JSONDecodeError, TypeError, RecursionError, ValueError):
            raise RelayProtocolError(error_code) from None
        if not isinstance(value, dict):
            raise RelayProtocolError(error_code)

        # Python's JSON decoder also accepts numeric exponents such as 1e999
        # and converts them to infinity. Reject non-finite floats recursively
        # without relying on recursive traversal of attacker-controlled data.
        pending = [value]
        while pending:
            current = pending.pop()
            if isinstance(current, float):
                if not math.isfinite(current):
                    raise RelayProtocolError(error_code)
            elif isinstance(current, str):
                try:
                    current.encode("utf-8")
                except UnicodeEncodeError:
                    raise RelayProtocolError(error_code) from None
            elif isinstance(current, dict):
                pending.extend(current.keys())
                pending.extend(current.values())
            elif isinstance(current, list):
                pending.extend(current)
        return value

    def submit(self, task: dict[str, Any]) -> dict[str, str]:
        """Create tasks/<id>.json once; identical retries are idempotent."""
        if not isinstance(task, dict):
            raise RelayProtocolError("invalid_task")
        try:
            validated = validate_task(self._canonical(task))
        except (BridgeError, TypeError, ValueError):
            raise RelayProtocolError("invalid_task") from None
        if validated["schema_version"] != 2:
            raise RelayProtocolError("schema_v2_required")

        task_id = validated["task_id"]
        relative = f"tasks/{task_id}.json"
        payload = self._canonical(validated)
        existing = self._read_file(self.request_branch, relative)
        if existing is not None:
            if self._decode_object(existing, "existing_task_invalid", max_bytes=3_000_000) != validated:
                raise RelayProtocolError("task_id_conflict")
            return {
                "status": "queued",
                "task_id": task_id,
                "request_branch": self.request_branch,
                "result_branch": self.result_branch,
            }

        try:
            self._create_file(self.request_branch, relative, payload)
        except FileExistsError:
            # A concurrent identical submission is safe; a different payload
            # under the same ID is a hard conflict, never an overwrite.
            raced = self._read_file(self.request_branch, relative)
            if raced is None or self._decode_object(raced, "existing_task_invalid", max_bytes=3_000_000) != validated:
                raise RelayProtocolError("task_id_conflict") from None
        return {
            "status": "queued",
            "task_id": task_id,
            "request_branch": self.request_branch,
            "result_branch": self.result_branch,
        }

    def get_status(self, task_id: str) -> dict[str, Any]:
        """Return queued/expired or a schema- and task-correlated Bridge result."""
        if not isinstance(task_id, str) or not re.fullmatch(r"[a-f0-9]{32}", task_id):
            raise RelayProtocolError("invalid_task_id")
        request_path = f"tasks/{task_id}.json"
        result_path = f"results/{task_id}.json"
        raw_task = self._read_file(self.request_branch, request_path)
        if raw_task is None:
            raise RelayProtocolError("task_not_found")
        task = self._decode_object(raw_task, "stored_task_invalid", max_bytes=3_000_000)
        try:
            created = parse_utc(task.get("created_at"))
            expires = parse_utc(task.get("expires_at"))
            now = self._now().astimezone(dt.timezone.utc)
            if (
                created > now + dt.timedelta(minutes=5)
                or expires <= created
                or expires - created > dt.timedelta(hours=24)
            ):
                raise RelayProtocolError("stored_task_invalid")
            # Reuse the Bridge's strict schema/operation validator while
            # neutralizing only its wall-clock expiry check. Original task
            # timestamps are independently checked above and below.
            validation_copy = dict(task)
            validation_clock = dt.datetime.now(dt.timezone.utc)
            validation_copy["created_at"] = validation_clock.isoformat()
            validation_copy["expires_at"] = (validation_clock + dt.timedelta(hours=1)).isoformat()
            validated = validate_task(self._canonical(validation_copy))
        except (BridgeError, TypeError, ValueError):
            raise RelayProtocolError("stored_task_invalid") from None
        if validated["task_id"] != task_id or validated["schema_version"] != 2:
            raise RelayProtocolError("stored_task_mismatch")

        raw_result = self._read_file(self.result_branch, result_path)
        if raw_result is None:
            expired = expires <= now
            return {"status": "expired" if expired else "queued", "task_id": task_id}

        result = self._decode_object(raw_result, "invalid_result_json", max_bytes=3_000_000)
        common = {"schema_version", "task_id", "operation", "status", "completed_at"}
        if type(result.get("schema_version")) is not int or result["schema_version"] != 1:
            raise RelayProtocolError("invalid_result_schema")
        if result.get("task_id") != task_id:
            raise RelayProtocolError("result_task_id_mismatch")
        completed_at = result.get("completed_at")
        try:
            completed = parse_utc(completed_at)
        except (BridgeError, TypeError):
            raise RelayProtocolError("invalid_result_timestamp") from None
        if completed < created or completed > now + dt.timedelta(minutes=5):
            raise RelayProtocolError("result_timestamp_out_of_range")

        if result.get("status") == "success":
            if completed > expires:
                raise RelayProtocolError("result_timestamp_out_of_range")
            if set(result) != common | {"result"}:
                raise RelayProtocolError("invalid_success_result_schema")
            if result.get("operation") != validated["operation"]:
                raise RelayProtocolError("result_operation_mismatch")
            if not isinstance(result.get("result"), dict):
                raise RelayProtocolError("invalid_result_payload")
            return {
                "status": "success",
                "task_id": task_id,
                "operation": result["operation"],
                "completed_at": completed.isoformat(),
                "result": result["result"],
            }

        if result.get("status") == "error":
            if set(result) != common | {"error_code"}:
                raise RelayProtocolError("invalid_error_result_schema")
            if result.get("operation") != "rejected_or_failed":
                raise RelayProtocolError("invalid_error_operation")
            error_code = result.get("error_code")
            if not isinstance(error_code, str) or not re.fullmatch(r"[a-z0-9_]{1,80}", error_code):
                raise RelayProtocolError("invalid_error_code")
            # The Bridge validates expiry when it picks up a task. If it first
            # sees an already-expired request, it publishes a terminal
            # task_expired error whose completed_at is necessarily after
            # expires_at. Surface that as expired, not as malformed JSON.
            if completed > expires:
                if error_code == "task_expired":
                    return {"status": "expired", "task_id": task_id}
                raise RelayProtocolError("result_timestamp_out_of_range")
            return {
                "status": "error",
                "task_id": task_id,
                "error_code": error_code,
                "completed_at": completed.isoformat(),
            }
        raise RelayProtocolError("invalid_result_status")

    def wait_for_result(
        self,
        task_id: str,
        *,
        timeout_seconds: float = 30,
        poll_interval: float = 1,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> dict[str, Any]:
        """Poll without confusing queued, timeout, expiry, error, and success."""
        if not 0 <= timeout_seconds <= 600 or not 0.1 <= poll_interval <= 10:
            raise RelayProtocolError("invalid_poll_timing")
        deadline = monotonic() + timeout_seconds
        while True:
            status = self.get_status(task_id)
            if status["status"] != "queued":
                return status
            remaining = deadline - monotonic()
            if remaining <= 0:
                return {"status": "timeout", "task_id": task_id}
            sleep(min(poll_interval, remaining))
