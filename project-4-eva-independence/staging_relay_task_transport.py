"""Fail-closed staging-only Git relay transport for existing-thread Bridge tasks.

The transport writes immutable tasks only to requests-v2 and reads correlated
results only from results-v2. Publishing means queued, never executed or sent.
No stable queue, ActivationConsumer, scheduler, or local runtime is touched.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Protocol, Any

REQUEST_BRANCH = "requests-v2"
RESULT_BRANCH = "results-v2"
_TASK_ID_RE = re.compile(r"[a-f0-9]{32}\Z")
_THREAD_ID_RE = re.compile(r"[A-Za-z0-9_-]{16,80}\Z")


class RelayTransportError(ValueError):
    """Raised when staging relay input or output cannot be trusted."""


class RelayConflict(RelayTransportError):
    """An immutable task path already contains different bytes."""


class GitBackend(Protocol):
    def create_immutable_file(self, branch: str, path: str, content: bytes) -> str:
        """Create a file without force-pushing; return created or identical."""
        ...

    def read_file(self, branch: str, path: str) -> bytes | None:
        """Read one file from the fetched remote branch."""
        ...


class GitCliBackend:
    """Git plumbing backend; never switches or edits the caller's worktree."""

    def __init__(self, repository: str | Path, *, remote: str = "origin"):
        self.repository = Path(repository).expanduser().resolve()
        if not (self.repository / ".git").exists():
            raise RelayTransportError("relay_repository_not_initialized")
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", remote):
            raise RelayTransportError("relay_remote_invalid")
        self.remote = remote

    def _run(self, args: list[str], *, input_bytes: bytes | None = None,
             env: dict[str, str] | None = None) -> bytes:
        completed = subprocess.run(
            ["git", "-C", str(self.repository), *args],
            input=input_bytes, capture_output=True, check=False,
            timeout=60, env=env,
        )
        if completed.returncode:
            raise RelayTransportError("git_transport_operation_failed")
        return completed.stdout

    def _ref(self, branch: str) -> str:
        if branch not in {REQUEST_BRANCH, RESULT_BRANCH}:
            raise RelayTransportError("relay_branch_not_allowed")
        return f"refs/remotes/{self.remote}/{branch}"

    def _fetch(self, branch: str) -> None:
        self._run([
            "fetch", "--no-tags", self.remote,
            f"+refs/heads/{branch}:{self._ref(branch)}",
        ])

    def read_file(self, branch: str, path: str) -> bytes | None:
        ref = self._ref(branch)
        self._fetch(branch)
        object_name = f"{ref}:{path}"
        listing = subprocess.run(
            ["git", "-C", str(self.repository), "ls-tree", "-r", "--name-only", ref, "--", path],
            capture_output=True, check=False, timeout=20,
        )
        if listing.returncode:
            raise RelayTransportError("git_read_failed")
        if path.encode("utf-8") not in listing.stdout.splitlines():
            return None
        return self._run(["show", object_name])

    def create_immutable_file(self, branch: str, path: str, content: bytes) -> str:
        ref = self._ref(branch)
        self._fetch(branch)
        current = self.read_file(branch, path)
        if current is not None:
            if current == content:
                return "identical"
            raise RelayConflict("relay_immutable_task_conflict")

        base = self._run(["rev-parse", f"{ref}^{{commit}}"]).decode("ascii").strip()
        blob = self._run(["hash-object", "-w", "--stdin"], input_bytes=content).decode("ascii").strip()
        with tempfile.TemporaryDirectory(prefix="eva-relay-index-") as temp:
            index_path = str(Path(temp) / "index")
            index_env = os.environ.copy()
            index_env["GIT_INDEX_FILE"] = index_path
            self._run(["read-tree", base], env=index_env)
            self._run([
                "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}",
            ], env=index_env)
            tree = self._run(["write-tree"], env=index_env).decode("ascii").strip()
        commit = self._run([
            "commit-tree", tree, "-p", base, "-m", "Publish immutable EVA staging task",
        ], input_bytes=None).decode("ascii").strip()
        pushed = subprocess.run(
            ["git", "-C", str(self.repository), "push", self.remote,
             f"{commit}:refs/heads/{branch}"],
            capture_output=True, check=False, timeout=60,
        )
        if pushed.returncode:
            # A concurrent writer may have won. Accept only the exact same bytes.
            current = self.read_file(branch, path)
            if current == content:
                return "identical"
            if current is not None:
                raise RelayConflict("relay_immutable_task_conflict")
            raise RelayTransportError("relay_push_rejected")
        verified = self.read_file(branch, path)
        if verified != content:
            raise RelayTransportError("relay_publish_verification_failed")
        return "created"


def _utc(value: Any, code: str) -> dt.datetime:
    if not isinstance(value, str):
        raise RelayTransportError(code)
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise RelayTransportError(code) from exc
    if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
        raise RelayTransportError(code)
    return parsed.astimezone(dt.timezone.utc)


class StagingRelayTaskTransport:
    """Queue and correlate Bridge tasks on the two staging-only relay branches."""

    request_branch = REQUEST_BRANCH
    result_branch = RESULT_BRANCH

    def __init__(self, backend: GitBackend):
        self.backend = backend

    def publish_existing_thread_task(
        self, task: dict[str, Any], *, now: dt.datetime | None = None,
    ) -> dict[str, str]:
        current = now or dt.datetime.now(dt.timezone.utc)
        if current.tzinfo is None or current.utcoffset() != dt.timedelta(0):
            raise RelayTransportError("transport_clock_must_be_utc")
        required = {
            "schema_version", "task_id", "created_at", "expires_at",
            "operation", "parameters",
        }
        if not isinstance(task, dict) or set(task) != required:
            raise RelayTransportError("transport_task_schema_invalid")
        task_id = task.get("task_id")
        if not isinstance(task_id, str) or not _TASK_ID_RE.fullmatch(task_id):
            raise RelayTransportError("transport_task_id_invalid")
        if task.get("schema_version") != 2 or type(task.get("schema_version")) is not int:
            raise RelayTransportError("transport_schema_v2_required")
        params = task.get("parameters")
        if (
            task.get("operation") != "desktop_action"
            or not isinstance(params, dict)
            or set(params) != {"action", "text", "expected_thread_id"}
            or params.get("action") != "continue_existing_chatgpt_thread_and_send"
            or not isinstance(params.get("text"), str)
            or not params["text"].strip()
            or len(params["text"]) > 1000
            or not isinstance(params.get("expected_thread_id"), str)
            or not _THREAD_ID_RE.fullmatch(params["expected_thread_id"])
        ):
            raise RelayTransportError("transport_existing_thread_task_invalid")
        created = _utc(task.get("created_at"), "transport_created_at_invalid")
        expires = _utc(task.get("expires_at"), "transport_expires_at_invalid")
        if created > current + dt.timedelta(minutes=1) or expires <= current:
            raise RelayTransportError("transport_task_expired_or_future")
        if expires <= created or expires - created > dt.timedelta(minutes=5):
            raise RelayTransportError("transport_task_lifetime_invalid")

        payload = json.dumps(
            task, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")
        outcome = self.backend.create_immutable_file(
            REQUEST_BRANCH, f"tasks/{task_id}.json", payload,
        )
        if outcome not in {"created", "identical"}:
            raise RelayTransportError("transport_publish_outcome_invalid")
        return {"status": "queued", "task_id": task_id, "publication": outcome}

    def read_published_task(self, task_id: str) -> dict[str, Any] | None:
        """Read the immutable queued task to recover its trusted expected thread ID."""
        if not isinstance(task_id, str) or not _TASK_ID_RE.fullmatch(task_id):
            raise RelayTransportError("transport_task_id_invalid")
        raw = self.backend.read_file(REQUEST_BRANCH, f"tasks/{task_id}.json")
        if raw is None:
            return None
        if len(raw) > 16_384:
            raise RelayTransportError("transport_task_too_large")
        try:
            task = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RelayTransportError("transport_task_invalid_json") from exc
        required = {
            "schema_version", "task_id", "created_at", "expires_at",
            "operation", "parameters",
        }
        params = task.get("parameters") if isinstance(task, dict) else None
        if (
            not isinstance(task, dict)
            or set(task) != required
            or type(task.get("schema_version")) is not int
            or task["schema_version"] != 2
            or task.get("task_id") != task_id
            or task.get("operation") != "desktop_action"
            or not isinstance(params, dict)
            or set(params) != {"action", "text", "expected_thread_id"}
            or params.get("action") != "continue_existing_chatgpt_thread_and_send"
            or not isinstance(params.get("text"), str)
            or not params["text"].strip()
            or len(params["text"]) > 1000
            or not isinstance(params.get("expected_thread_id"), str)
            or not _THREAD_ID_RE.fullmatch(params["expected_thread_id"])
        ):
            raise RelayTransportError("transport_published_task_schema_invalid")
        created = _utc(task.get("created_at"), "transport_created_at_invalid")
        expires = _utc(task.get("expires_at"), "transport_expires_at_invalid")
        if expires <= created or expires - created > dt.timedelta(minutes=5):
            raise RelayTransportError("transport_task_lifetime_invalid")
        return task

    def read_task_result(
        self, task_id: str, *, now: dt.datetime | None = None,
        created_at: str | None = None, expires_at: str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(task_id, str) or not _TASK_ID_RE.fullmatch(task_id):
            raise RelayTransportError("transport_task_id_invalid")
        current = now or dt.datetime.now(dt.timezone.utc)
        if current.tzinfo is None or current.utcoffset() != dt.timedelta(0):
            raise RelayTransportError("transport_clock_must_be_utc")
        raw = self.backend.read_file(RESULT_BRANCH, f"results/{task_id}.json")
        if raw is None:
            return {"status": "pending", "task_id": task_id}
        if len(raw) > 256_000:
            raise RelayTransportError("transport_result_too_large")
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RelayTransportError("transport_result_invalid_json") from exc
        if not isinstance(result, dict):
            raise RelayTransportError("transport_result_schema_invalid")
        common = {"schema_version", "task_id", "operation", "status", "completed_at"}
        if (
            type(result.get("schema_version")) is not int
            or result["schema_version"] != 1
            or result.get("task_id") != task_id
        ):
            raise RelayTransportError("transport_result_correlation_mismatch")
        completed_at = _utc(
            result.get("completed_at"), "transport_result_timestamp_invalid",
        )
        task_created_at = (
            _utc(created_at, "transport_task_creation_invalid")
            if created_at is not None else None
        )
        if task_created_at is not None and completed_at < task_created_at:
            raise RelayTransportError("transport_result_before_task_creation")
        task_expires_at = (
            _utc(expires_at, "transport_task_expiry_invalid")
            if expires_at is not None else None
        )
        # An after-expiry success is terminally expired even if a poll observes
        # it before its claimed completion timestamp. Do not misclassify it as
        # an ordinary future-dated result.
        if (
            result.get("status") == "success"
            and task_expires_at is not None
            and completed_at >= task_expires_at
        ):
            return {
                "status": "failed",
                "task_id": task_id,
                "error_code": "task_expired",
            }
        if completed_at > current.astimezone(dt.timezone.utc):
            raise RelayTransportError("transport_result_from_future")
        if result.get("status") == "success":
            if set(result) != common | {"result"} or result.get("operation") != "desktop_action":
                raise RelayTransportError("transport_success_result_schema_invalid")
            if not isinstance(result.get("result"), dict):
                raise RelayTransportError("transport_success_payload_invalid")
            return {"status": "completed", "task_id": task_id, "result": result["result"]}
        if result.get("status") == "error":
            if (
                set(result) != common | {"error_code"}
                or result.get("operation") != "rejected_or_failed"
                or not isinstance(result.get("error_code"), str)
                or not re.fullmatch(r"[a-z0-9_]{1,80}", result["error_code"])
            ):
                raise RelayTransportError("transport_error_result_schema_invalid")
            return {"status": "failed", "task_id": task_id, "error_code": result["error_code"]}
        raise RelayTransportError("transport_result_status_invalid")
