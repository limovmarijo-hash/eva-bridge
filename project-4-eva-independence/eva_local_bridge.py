#!/usr/bin/env python3
"""Supervised outbound-only task bridge for Slobodna EVA.

The bridge polls a PRIVATE GitHub relay repository over Git. Diagnostic tasks
remain fixed and read-only. Mutating file, PowerShell, and desktop operations
use strict schemas and require a local interactive approval prompt.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from bridge_capabilities import CapabilityError, run_capability

BRIDGE_VERSION = "0.4.0"
MAX_RESULT_BYTES = 3_000_000
TASK_ID_RE = re.compile(r"^[a-f0-9]{32}$")
ALLOWED_OPERATIONS = {
    "health_check", "powershell_diagnostics", "ollama_list",
    "ollama_running", "run_project_tests", "compile_project",
    "file_install", "powershell_exec", "desktop_action",
}
EXCLUDED_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache"}
POWERSHELL_DIAGNOSTIC = r"""
$os = Get-CimInstance Win32_OperatingSystem
$drive = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
[pscustomobject]@{
  PowerShellVersion = $PSVersionTable.PSVersion.ToString()
  WindowsVersion = [Environment]::OSVersion.Version.ToString()
  TotalMemoryGB = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
  FreeMemoryGB = [math]::Round($os.FreePhysicalMemory / 1MB, 1)
  CDriveFreeGB = [math]::Round($drive.FreeSpace / 1GB, 1)
} | ConvertTo-Json -Compress
"""


class BridgeError(RuntimeError):
    pass


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def parse_utc(value: str) -> dt.datetime:
    if not isinstance(value, str):
        raise BridgeError("invalid_timestamp")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise BridgeError("invalid_timestamp") from exc
    if parsed.tzinfo is None:
        raise BridgeError("timestamp_must_be_timezone_aware")
    return parsed.astimezone(dt.timezone.utc)


def reject_linked_path_components(path: Path, error_code: str) -> None:
    """Reject symlink/junction redirection in every existing path component.

    Keep the supplied path lexical until this check is complete: resolve() would
    erase evidence that a configured path traversed a link.
    """
    supplied = Path(os.fspath(path))
    if os.pardir in supplied.parts:
        raise BridgeError(error_code)
    absolute = Path(os.path.abspath(os.fspath(supplied)))
    current = Path(absolute.anchor)
    for component in absolute.parts[1:]:
        current = current / component
        is_junction = getattr(current, "is_junction", None)
        try:
            linked = current.is_symlink() or (callable(is_junction) and is_junction())
        except OSError:
            raise BridgeError(error_code) from None
        if linked:
            raise BridgeError(error_code)


def _strict_json_object(raw: str, error_code: str) -> dict[str, Any]:
    """Decode an untrusted JSON object with duplicate-key and numeric guards."""
    if not isinstance(raw, str):
        raise BridgeError(error_code)

    def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in pairs:
            if key in value:
                raise BridgeError(error_code)
            value[key] = item
        return value

    def reject_nonstandard_constant(value: str) -> Any:
        raise BridgeError(error_code)

    # Match the staging relay's portable nesting ceiling before json.loads.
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
                raise BridgeError(error_code)
        elif char in "]}":
            depth -= 1

    try:
        value = json.loads(
            raw,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_nonstandard_constant,
        )
    except (json.JSONDecodeError, TypeError, RecursionError, ValueError):
        raise BridgeError(error_code) from None
    if not isinstance(value, dict):
        raise BridgeError(error_code)

    pending = [value]
    while pending:
        current = pending.pop()
        if isinstance(current, float):
            if not math.isfinite(current):
                raise BridgeError(error_code)
        elif isinstance(current, dict):
            pending.extend(current.values())
        elif isinstance(current, list):
            pending.extend(current)
    return value


def validate_task(raw: str) -> dict[str, Any]:
    if len(raw.encode("utf-8")) > 3_000_000:
        raise BridgeError("task_too_large")
    task = _strict_json_object(raw, "invalid_json")
    required = {
        "schema_version", "task_id", "created_at", "expires_at",
        "operation", "parameters",
    }
    if not isinstance(task, dict) or set(task) != required:
        raise BridgeError("invalid_task_schema")
    if type(task["schema_version"]) is not int or task["schema_version"] not in {1, 2}:
        raise BridgeError("unsupported_schema_version")
    task_id = task["task_id"]
    if not isinstance(task_id, str) or not TASK_ID_RE.fullmatch(task_id):
        raise BridgeError("invalid_task_id")
    operation = task["operation"]
    if not isinstance(operation, str) or operation not in ALLOWED_OPERATIONS:
        raise BridgeError("operation_not_allowed")
    if operation in {"file_install", "powershell_exec", "desktop_action"} and task["schema_version"] != 2:
        raise BridgeError("capability_requires_schema_v2")
    parameters = task["parameters"]
    if not isinstance(parameters, dict):
        raise BridgeError("parameters_not_supported")
    if operation in {
        "health_check", "powershell_diagnostics", "ollama_list",
        "ollama_running", "run_project_tests", "compile_project",
    }:
        if parameters:
            raise BridgeError("parameters_not_supported")
    elif operation == "file_install":
        if set(parameters) != {"relative_path", "content_base64", "sha256"}:
            raise BridgeError("invalid_file_install_schema")
    elif operation == "powershell_exec":
        if set(parameters) != {"script_base64", "sha256", "timeout_seconds"}:
            raise BridgeError("invalid_powershell_schema")
        if type(parameters["timeout_seconds"]) is not int or not 1 <= parameters["timeout_seconds"] <= 600:
            raise BridgeError("invalid_timeout")
    elif operation == "desktop_action":
        action = parameters.get("action")
        shapes = {
            "inspect_active_window": {"action"},
            "open_new_chatgpt_window_and_send": {"action", "text"},
            "click": {"action", "x", "y"},
            "press_key": {"action", "key"},
            "type_text": {"action", "text"},
            "type_text_and_enter": {"action", "text"},
            "continue_existing_chatgpt_thread_and_send": {"action", "text", "expected_thread_id"},
        }
        if action not in shapes or set(parameters) != shapes[action]:
            raise BridgeError("desktop_action_not_allowed")
    created = parse_utc(task["created_at"])
    expires = parse_utc(task["expires_at"])
    now = utc_now()
    if created > now + dt.timedelta(minutes=5):
        raise BridgeError("task_created_in_future")
    if expires <= created:
        raise BridgeError("invalid_task_time_order")
    if expires <= now:
        raise BridgeError("task_expired")
    if expires - created > dt.timedelta(hours=24):
        raise BridgeError("task_lifetime_too_long")
    return task


def validate_handoff_event(raw: str, *, allow_expired: bool = False) -> dict[str, Any]:
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > 8192:
        raise BridgeError("handoff_event_too_large")
    event = _strict_json_object(raw, "invalid_handoff_json")
    required = {"schema_version", "event_id", "event_type", "created_at", "expires_at", "task", "source"}
    if not isinstance(event, dict) or set(event) != required:
        raise BridgeError("invalid_handoff_schema")
    if type(event["schema_version"]) is not int or event["schema_version"] != 1:
        raise BridgeError("unsupported_handoff_schema")
    event_id = event["event_id"]
    if not isinstance(event_id, str) or not re.fullmatch(r"[a-f0-9]{32}", event_id):
        raise BridgeError("invalid_handoff_event_id")
    if event["event_type"] != "eva.task.completed":
        raise BridgeError("invalid_handoff_event_type")
    task = event["task"]
    if not isinstance(task, dict) or set(task) != {
        "task_id", "objective", "summary", "status", "completed_steps"
    }:
        raise BridgeError("invalid_handoff_task")
    task_id = task["task_id"]
    if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", task_id):
        raise BridgeError("invalid_handoff_task_id")
    expected_id = hashlib.sha256(
        ("eva.task.completed:" + task_id).encode("utf-8")
    ).hexdigest()[:32]
    if event_id != expected_id:
        raise BridgeError("handoff_event_id_mismatch")
    for field in ("objective", "summary"):
        value = task[field]
        if not isinstance(value, str) or not value.strip() or len(value) > 500:
            raise BridgeError("invalid_handoff_" + field)
        if re.search(r"(?i)(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S+|gh[pousr]_[A-Za-z0-9]{20,}|(?i:bearer)\s+[A-Za-z0-9._~+/-]{16,}", value):
            raise BridgeError("sensitive_handoff_content")
    if task["status"] != "completed" or type(task["completed_steps"]) is not int or not 0 <= task["completed_steps"] <= 1000:
        raise BridgeError("invalid_handoff_completion")
    if event["source"] != {"project": "Project 4", "component": "autonomous_loop"}:
        raise BridgeError("invalid_handoff_source")
    created, expires = parse_utc(event["created_at"]), parse_utc(event["expires_at"])
    now = utc_now()
    if created > now + dt.timedelta(minutes=5) or expires <= created or expires - created > dt.timedelta(hours=24):
        raise BridgeError("invalid_handoff_time_order")
    if expires <= now and not allow_expired:
        raise BridgeError("handoff_expired")
    return event


def _run(
    args: list[str], *, cwd: Path | None = None, timeout: int = 60,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args, cwd=str(cwd) if cwd else None, text=True,
        encoding="utf-8", errors="replace", capture_output=True,
        timeout=timeout, check=False, env=env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def git(repo: Path, *args: str, timeout: int = 90) -> str:
    completed = _run(["git", "-C", str(repo), *args], timeout=timeout)
    if completed.returncode:
        raise BridgeError("git_operation_failed")
    return completed.stdout.strip()


def _powershell_executable() -> str:
    for candidate in ("pwsh.exe", "powershell.exe", "pwsh", "powershell"):
        found = shutil.which(candidate)
        if found:
            return found
    raise BridgeError("powershell_not_found")


def run_operation(
    operation: str, project_root: Path, parameters: dict[str, Any] | None = None,
    *, auto_approve_powershell: bool = False,
    auto_approve_desktop_actions: bool = False,
) -> dict[str, Any]:
    started = time.monotonic()
    if operation in {"file_install", "powershell_exec", "desktop_action"}:
        try:
            result = run_capability(
                operation, parameters or {}, project_root,
                auto_approve_powershell=auto_approve_powershell,
                auto_approve_desktop_actions=auto_approve_desktop_actions,
            )
        except CapabilityError as exc:
            raise BridgeError(str(exc)) from exc
        result["duration_seconds"] = round(time.monotonic() - started, 3)
        return result
    if operation == "health_check":
        result = {
            "bridge_version": BRIDGE_VERSION,
            "python_version": platform.python_version(),
            "platform": platform.system(),
            "project_available": project_root.is_dir(),
            "ollama_cli_available": shutil.which("ollama") is not None,
            "powershell_available": any(
                shutil.which(name) for name in ("pwsh.exe", "powershell.exe", "pwsh", "powershell")
            ),
        }
    elif operation == "powershell_diagnostics":
        completed = _run(
            [_powershell_executable(), "-NoLogo", "-NoProfile", "-NonInteractive",
             "-Command", POWERSHELL_DIAGNOSTIC],
            timeout=45,
        )
        if completed.returncode:
            raise BridgeError("powershell_diagnostic_failed")
        try:
            result = json.loads(completed.stdout.strip())
        except json.JSONDecodeError as exc:
            raise BridgeError("powershell_diagnostic_invalid_output") from exc
        allowed = {"PowerShellVersion", "WindowsVersion", "TotalMemoryGB", "FreeMemoryGB", "CDriveFreeGB"}
        if not isinstance(result, dict) or set(result) != allowed:
            raise BridgeError("powershell_diagnostic_schema_mismatch")
    elif operation in {"ollama_list", "ollama_running"}:
        executable = shutil.which("ollama")
        if not executable:
            raise BridgeError("ollama_not_found")
        subcommand = "list" if operation == "ollama_list" else "ps"
        completed = _run([executable, subcommand], timeout=30)
        if completed.returncode:
            raise BridgeError("ollama_command_failed")
        names = []
        for line in completed.stdout.splitlines()[1:]:
            fields = line.split()
            if fields:
                names.append(fields[0])
        result = {"models": names[:50], "count": len(names)}
    elif operation == "run_project_tests":
        if not (project_root / "tests").is_dir():
            raise BridgeError("tests_directory_missing")
        completed = _run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
            cwd=project_root, timeout=900,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        output = completed.stdout + "\n" + completed.stderr
        match = re.search(r"Ran\s+(\d+)\s+tests?", output)
        result = {
            "exit_code": completed.returncode,
            "tests_run": int(match.group(1)) if match else None,
            "passed": completed.returncode == 0 and "OK" in output,
            "failure_present": completed.returncode != 0,
        }
    elif operation == "compile_project":
        import py_compile
        compiled = 0
        # Keep generated bytecode outside the user's project tree.
        with tempfile.TemporaryDirectory(prefix="eva-bridge-compile-") as temp_dir:
            for path in project_root.rglob("*.py"):
                relative_parts = path.relative_to(project_root).parts
                if path.is_symlink() or any(part in EXCLUDED_DIRS for part in relative_parts):
                    continue
                try:
                    target = Path(temp_dir) / f"{compiled}.pyc"
                    py_compile.compile(str(path), cfile=str(target), doraise=True)
                    compiled += 1
                except (OSError, py_compile.PyCompileError):
                    raise BridgeError("python_compile_failed") from None
        result = {"files_compiled": compiled, "passed": True}
    else:
        raise BridgeError("operation_not_allowed")
    result["duration_seconds"] = round(time.monotonic() - started, 3)
    return result


class Relay:
    def __init__(
        self, path: Path, remote: str,
        request_branch: str = "requests", result_branch: str = "results",
    ):
        self.path = path
        self.remote = remote
        branch_re = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,100}$")
        if not branch_re.fullmatch(request_branch) or not branch_re.fullmatch(result_branch):
            raise BridgeError("invalid_relay_branch")
        if ".." in request_branch or ".." in result_branch:
            raise BridgeError("invalid_relay_branch")
        self.request_branch = request_branch
        self.result_branch = result_branch
        self._rejected_response_receipts: set[tuple[str, str]] = set()
        if not (path / ".git").is_dir():
            raise BridgeError("relay_repository_not_initialized")

    def refresh(self) -> None:
        git(self.path, "fetch", "--no-tags", self.remote,
            f"+refs/heads/{self.request_branch}:refs/remotes/origin/{self.request_branch}")
        git(self.path, "fetch", "--no-tags", self.remote,
            f"+refs/heads/{self.result_branch}:refs/remotes/origin/{self.result_branch}")
        git(self.path, "switch", self.result_branch)
        git(self.path, "pull", "--ff-only", self.remote, self.result_branch)

    def task_paths(self) -> list[str]:
        listing = git(self.path, "ls-tree", "-r", "--name-only", f"origin/{self.request_branch}")
        return sorted(
            item for item in listing.splitlines()
            if re.fullmatch(r"tasks/[a-f0-9]{32}\.json", item)
        )

    def result_exists(self, task_id: str) -> bool:
        completed = _run(
            ["git", "-C", str(self.path), "cat-file", "-e",
             f"origin/{self.result_branch}:results/{task_id}.json"],
            timeout=20,
        )
        return completed.returncode == 0

    def read_task(self, path: str) -> str:
        return git(self.path, "show", f"origin/{self.request_branch}:{path}")

    def publish_handoff_event(self, event: dict[str, Any]) -> None:
        if not isinstance(event, dict):
            raise BridgeError("invalid_handoff_schema")
        try:
            event = validate_handoff_event(json.dumps(event, ensure_ascii=False))
        except (TypeError, ValueError):
            raise BridgeError("invalid_handoff_schema") from None
        event_id = event["event_id"]
        relative = f"events/{event_id}.json"
        existing = _run(
            ["git", "-C", str(self.path), "cat-file", "-e",
             f"origin/{self.result_branch}:{relative}"],
            timeout=20,
        )
        if existing.returncode == 0:
            try:
                remote_event = _strict_json_object(git(self.path, "show", f"origin/{self.result_branch}:{relative}"), "existing_handoff_invalid")
            except (BridgeError, json.JSONDecodeError):
                raise BridgeError("existing_handoff_invalid") from None
            if remote_event != event:
                raise BridgeError("handoff_event_collision")
            return

        events_dir = self.path / "events"
        is_junction = getattr(events_dir, "is_junction", None)
        try:
            if events_dir.is_symlink() or (callable(is_junction) and is_junction()):
                raise BridgeError("unsafe_events_directory")
            events_dir.mkdir(exist_ok=True)
            if (
                events_dir.is_symlink()
                or (callable(is_junction) and is_junction())
                or not events_dir.is_dir()
                or events_dir.resolve().parent != self.path.resolve()
            ):
                raise BridgeError("unsafe_events_directory")
        except BridgeError:
            raise
        except OSError:
            raise BridgeError("unsafe_events_directory") from None

        target = events_dir / f"{event_id}.json"
        target_is_junction = getattr(target, "is_junction", None)
        if target.is_symlink() or (callable(target_is_junction) and target_is_junction()):
            raise BridgeError("unsafe_handoff_target")
        payload = json.dumps(event, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        if target.exists() and target.read_text(encoding="utf-8") != payload:
            raise BridgeError("handoff_event_collision")
        if not target.exists():
            fd, temporary_name = tempfile.mkstemp(
                prefix=f".{event_id}.", suffix=".tmp", dir=str(events_dir)
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="") as temporary:
                    temporary.write(payload)
                os.replace(temporary_name, target)
            finally:
                try:
                    os.unlink(temporary_name)
                except FileNotFoundError:
                    pass
        git(self.path, "add", "--", relative)
        staged = _run(["git", "-C", str(self.path), "diff", "--cached", "--quiet"], timeout=20)
        if staged.returncode not in (0, 1):
            raise BridgeError("handoff_stage_check_failed")
        if staged.returncode == 1:
            git(self.path, "commit", "-m", f"Publish EVA development handoff {event_id}")
        try:
            git(self.path, "push", self.remote, self.result_branch)
        except BridgeError:
            git(self.path, "pull", "--rebase", self.remote, self.result_branch)
            git(self.path, "push", self.remote, self.result_branch)

    def flush_handoff_outbox(self, outbox: Path) -> int:
        reject_linked_path_components(outbox, "unsafe_handoff_outbox")
        if not outbox.exists():
            return 0
        if not outbox.is_dir():
            raise BridgeError("unsafe_handoff_outbox")

        published = 0
        for path in sorted(outbox.glob("*.json"))[:100]:
            try:
                reject_linked_path_components(path, "unsafe_handoff_outbox_file")
                if not path.is_file() or path.parent != outbox:
                    raise BridgeError("unsafe_handoff_outbox_file")
                before = path.lstat()
                raw = path.read_text(encoding="utf-8")
                event = validate_handoff_event(raw)
                if path.stem != event["event_id"]:
                    raise BridgeError("handoff_filename_mismatch")
                self.publish_handoff_event(event)
                reject_linked_path_components(path, "unsafe_handoff_outbox_file")
                if not path.is_file() or path.parent != outbox:
                    raise BridgeError("unsafe_handoff_outbox_file")
                after = path.lstat()
                if (
                    before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns
                ) != (
                    after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns
                ):
                    raise BridgeError("handoff_outbox_file_changed")
                path.unlink()
                published += 1
            except Exception as exc:
                reason = exc.args[0] if isinstance(exc, BridgeError) and exc.args else "handoff_publish_failed"
                logging.getLogger("eva_local_bridge").warning(
                    "handoff_pending file_id=%s reason=%s",
                    path.stem[:32], str(reason)[:80],
                )
        return published

    def import_gpt_responses(self, inbox: Path) -> int:
        """Import only correlated, hash-verified GPT responses into EVA's local inbox.

        Valid non-response receipts (failed/submitted_attempted) are terminal
        handoff outcomes, not malformed GPT responses and never enter the inbox.
        """
        listing = git(self.path, "ls-tree", "-r", "--name-only", f"origin/{self.result_branch}")
        names = set(listing.splitlines())
        response_paths = sorted(
            name for name in names
            if re.fullmatch(r"activations/[a-f0-9]{32}\.json", name)
        )
        imported = 0
        for relative in response_paths:
            event_id = Path(relative).stem
            if f"events/{event_id}.json" not in names:
                continue
            target = inbox / f"{event_id}.json"
            try:
                reject_linked_path_components(inbox, "unsafe_response_inbox")
                if inbox.exists() and not inbox.is_dir():
                    raise BridgeError("unsafe_response_inbox")

                processed_dir = inbox / "processed"
                reject_linked_path_components(
                    processed_dir, "unsafe_response_processed_directory"
                )
                if processed_dir.exists() and not processed_dir.is_dir():
                    raise BridgeError("unsafe_response_processed_directory")

                reject_linked_path_components(target, "unsafe_response_target")
                processed_target = processed_dir / target.name
                processed_target_is_junction = getattr(processed_target, "is_junction", None)
                if (
                    processed_target.is_symlink()
                    or (callable(processed_target_is_junction) and processed_target_is_junction())
                ):
                    raise BridgeError("unsafe_processed_response_target")
                if target.exists() or processed_target.exists():
                    continue

                receipt = _strict_json_object(git(self.path, "show", f"origin/{self.result_branch}:{relative}"), "invalid_gpt_receipt_schema")
                if not isinstance(receipt, dict):
                    raise BridgeError("invalid_gpt_receipt_schema")
                common = {"schema_version", "event_id", "correlation_id", "status", "recorded_at"}
                status = receipt.get("status")
                if status in {"failed", "submitted_attempted"}:
                    if set(receipt) != common:
                        raise BridgeError("invalid_gpt_attempt_receipt")
                    if type(receipt["schema_version"]) is not int or receipt["schema_version"] != 1:
                        raise BridgeError("invalid_gpt_receipt_schema")
                    if receipt["event_id"] != event_id:
                        raise BridgeError("gpt_receipt_event_mismatch")
                    correlation_id = receipt["correlation_id"]
                    try:
                        if str(uuid.UUID(correlation_id)) != correlation_id:
                            raise ValueError
                    except (ValueError, TypeError, AttributeError):
                        raise BridgeError("invalid_gpt_receipt_correlation") from None
                    parse_utc(receipt["recorded_at"])
                    continue
                if status != "response_received":
                    raise BridgeError("invalid_gpt_receipt_status")

                required = common | {
                    "response_received_at", "response_sha256", "response_text", "thread_id",
                }
                if set(receipt) != required:
                    raise BridgeError("invalid_gpt_response_receipt")
                if type(receipt["schema_version"]) is not int or receipt["schema_version"] != 1:
                    raise BridgeError("invalid_gpt_response_schema")
                thread_id = receipt["thread_id"]
                if not isinstance(thread_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{16,80}", thread_id):
                    raise BridgeError("invalid_gpt_response_thread_id")
                if receipt["event_id"] != event_id:
                    raise BridgeError("gpt_response_event_mismatch")
                correlation_id = receipt["correlation_id"]
                try:
                    if str(uuid.UUID(correlation_id)) != correlation_id:
                        raise ValueError
                except (ValueError, TypeError, AttributeError):
                    raise BridgeError("invalid_gpt_response_correlation") from None
                parse_utc(receipt["recorded_at"])
                parse_utc(receipt["response_received_at"])
                response_text = receipt["response_text"]
                if not isinstance(response_text, str) or not response_text.strip() or len(response_text) > 30_000:
                    raise BridgeError("invalid_gpt_response_text")
                digest = hashlib.sha256(response_text.encode("utf-8")).hexdigest()
                if not isinstance(receipt["response_sha256"], str) or digest != receipt["response_sha256"]:
                    raise BridgeError("gpt_response_hash_mismatch")
                inbox.mkdir(parents=True, exist_ok=True)
                reject_linked_path_components(inbox, "unsafe_response_inbox")
                if not inbox.is_dir():
                    raise BridgeError("unsafe_response_inbox")
                inbox_stat = inbox.stat()
                inbox_identity = (inbox_stat.st_dev, inbox_stat.st_ino)
                reject_linked_path_components(target, "unsafe_response_target")
                # Keep the temporary file in the stable parent directory, not
                # inside inbox: replacing inbox must not redirect temp cleanup
                # or cause a different file to be linked at the reused path.
                fd, temporary_name = tempfile.mkstemp(
                    prefix=".gpt-response-", suffix=".tmp", dir=inbox.parent
                )
                try:
                    temporary_stat = os.fstat(fd)
                    temporary_identity = (temporary_stat.st_dev, temporary_stat.st_ino)
                except OSError:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
                    try:
                        os.unlink(temporary_name)
                    except FileNotFoundError:
                        pass
                    raise
                try:
                    try:
                        handle = os.fdopen(fd, "w", encoding="utf-8", newline="\n")
                    except BaseException:
                        # fdopen transfers ownership only when it returns a file object.
                        # If construction fails, close the raw mkstemp descriptor here.
                        try:
                            os.close(fd)
                        except OSError:
                            pass
                        raise
                    with handle:
                        json.dump(receipt, handle, ensure_ascii=False, sort_keys=True, indent=2)
                        handle.write("\n")
                        handle.flush()
                        os.fsync(handle.fileno())
                    current_inbox_stat = inbox.stat()
                    if (current_inbox_stat.st_dev, current_inbox_stat.st_ino) != inbox_identity:
                        raise BridgeError("unsafe_response_inbox")
                    source_stat = os.stat(temporary_name, follow_symlinks=False)
                    if (source_stat.st_dev, source_stat.st_ino) != temporary_identity:
                        raise BridgeError("unsafe_response_temp_file")
                    target_is_junction = getattr(target, "is_junction", None)
                    if target.is_symlink() or (callable(target_is_junction) and target_is_junction()):
                        raise BridgeError("unsafe_response_target")
                    if target.exists():
                        if not target.is_file():
                            raise BridgeError("unsafe_response_target")
                        existing = _strict_json_object(target.read_text(encoding="utf-8"), "gpt_response_inbox_conflict")
                        if existing != receipt:
                            raise BridgeError("gpt_response_inbox_conflict")
                    else:
                        # Publish with an atomic create-if-absent operation.
                        # os.replace() could overwrite a target created by another
                        # writer after the earlier existence check.
                        try:
                            os.link(temporary_name, target)
                        except FileExistsError:
                            target_is_junction = getattr(target, "is_junction", None)
                            if target.is_symlink() or (
                                callable(target_is_junction) and target_is_junction()
                            ):
                                raise BridgeError("unsafe_response_target")
                            if not target.is_file():
                                raise BridgeError("unsafe_response_target")
                            existing = _strict_json_object(
                                target.read_text(encoding="utf-8"),
                                "gpt_response_inbox_conflict",
                            )
                            if existing != receipt:
                                raise BridgeError("gpt_response_inbox_conflict")
                        else:
                            # Verify both the published inode and the inbox
                            # directory identity after the path-based link. If
                            # the directory was swapped during publication,
                            # remove only the link we just created.
                            published_stat = os.stat(target, follow_symlinks=False)
                            if (
                                published_stat.st_dev, published_stat.st_ino
                            ) != temporary_identity:
                                raise BridgeError("unsafe_response_target")
                            current_inbox_stat = inbox.stat()
                            if (
                                current_inbox_stat.st_dev, current_inbox_stat.st_ino
                            ) != inbox_identity:
                                # The inbox path no longer names the directory we
                                # validated. Do not unlink the published target by
                                # pathname: another writer can replace that leaf
                                # after any lstat/stat check and before unlink.
                                # Leave the untrusted-path artifact untouched and
                                # remove only our private temporary name below.
                                raise BridgeError("unsafe_response_inbox")
                            # Re-check the leaf after the parent identity check.
                            # A concurrent writer may replace the just-published
                            # name immediately after the first stat above. Count
                            # the import only if the target still names our inode
                            # at this final observation point.
                            final_target_stat = os.stat(target, follow_symlinks=False)
                            if (
                                final_target_stat.st_dev, final_target_stat.st_ino
                            ) != temporary_identity:
                                raise BridgeError("unsafe_response_target")
                            imported += 1
                finally:
                    try:
                        # The private temporary pathname may have been replaced
                        # after publication. Remove it only when it still names
                        # the inode created by this import operation.
                        cleanup_stat = os.stat(temporary_name, follow_symlinks=False)
                        if (
                            cleanup_stat.st_dev, cleanup_stat.st_ino
                        ) == temporary_identity:
                            os.unlink(temporary_name)
                    except FileNotFoundError:
                        pass
            except (BridgeError, json.JSONDecodeError, OSError, TypeError) as exc:
                reason = exc.args[0] if isinstance(exc, BridgeError) and exc.args else "invalid_gpt_response"
                warning_key = (event_id, str(reason)[:80])
                if warning_key not in self._rejected_response_receipts:
                    self._rejected_response_receipts.add(warning_key)
                    logging.getLogger("eva_local_bridge").warning(
                        "gpt_response_rejected event=%s reason=%s", event_id, str(reason)[:80]
                    )
        return imported

    def publish_result(self, task_id: str, value: dict[str, Any]) -> None:
        # Validate the identifier before constructing any filesystem path.
        # The poller already filters task filenames, but this method is also
        # a callable boundary and must not trust an arbitrary caller.
        if not isinstance(task_id, str) or not re.fullmatch(r"[a-f0-9]{32}", task_id):
            raise BridgeError("invalid_task_id")
        if not isinstance(value, dict):
            raise BridgeError("invalid_result")
        if value.get("task_id") != task_id:
            raise BridgeError("result_task_id_mismatch")
        results_dir = self.path / "results"
        is_junction = getattr(results_dir, "is_junction", None)
        try:
            if results_dir.is_symlink() or (callable(is_junction) and is_junction()):
                raise BridgeError("unsafe_results_directory")
            results_dir.mkdir(exist_ok=True)
            if (
                results_dir.is_symlink()
                or (callable(is_junction) and is_junction())
                or not results_dir.is_dir()
                or results_dir.resolve().parent != self.path.resolve()
            ):
                raise BridgeError("unsafe_results_directory")
        except BridgeError:
            raise
        except OSError:
            raise BridgeError("unsafe_results_directory") from None

        target = results_dir / f"{task_id}.json"
        payload = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
        if len(payload.encode("utf-8")) > MAX_RESULT_BYTES:
            # Keep the queue terminal: publish a compact protocol error instead
            # of leaving an oversized result that the relay can never consume.
            # Preserve the producer's actual completion time. A fresh
            # publication timestamp could move an otherwise timely result
            # past the task expiry while the fallback is being serialized.
            try:
                completed_at = parse_utc(value.get("completed_at")).isoformat()
            except BridgeError:
                completed_at = utc_now().isoformat()
            value = {
                "schema_version": 1,
                "task_id": task_id,
                "operation": "rejected_or_failed",
                "status": "error",
                "completed_at": completed_at,
                "error_code": "result_too_large",
            }
            payload = json.dumps(value, ensure_ascii=False, indent=2) + "\n"

        # A predictable .tmp path could be a pre-planted symlink. Create a
        # unique file atomically inside the verified results directory.
        fd, temporary_name = tempfile.mkstemp(
            prefix=f".{task_id}.", suffix=".tmp", dir=str(results_dir)
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as temporary:
                temporary.write(payload)
            os.replace(temporary_name, target)
        finally:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
        git(self.path, "add", "--", f"results/{task_id}.json")
        git(self.path, "commit", "-m", f"Record local bridge result {task_id}")
        try:
            git(self.path, "push", self.remote, self.result_branch)
        except BridgeError:
            git(self.path, "pull", "--rebase", self.remote, self.result_branch)
            git(self.path, "push", self.remote, self.result_branch)


def acquire_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode("ascii"))
        return fd
    except FileExistsError:
        try:
            pid = int(path.read_text(encoding="ascii").strip())
            os.kill(pid, 0)
        except (ValueError, OSError, ProcessLookupError):
            try:
                path.unlink()
            except OSError:
                pass
            return acquire_lock(path)
        raise BridgeError("bridge_already_running")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Slobodna EVA outbound-only local task bridge")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--once", action="store_true", help="poll once and exit")
    args = parser.parse_args(argv)
    config = _strict_json_object(args.config.read_text(encoding="utf-8-sig"), "invalid_config")
    project_root = Path(config["project_root"]).resolve()
    relay_path = Path(config["relay_path"]).resolve()
    remote = config.get("remote", "origin")
    poll_seconds = max(10, min(int(config.get("poll_seconds", 20)), 300))
    log_path = Path(config["log_path"]).resolve()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=log_path, level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8",
    )
    logger = logging.getLogger("eva_local_bridge")
    lock_path = Path(config["lock_path"]).resolve()
    lock_fd = acquire_lock(lock_path)
    relay = Relay(
        relay_path, remote,
        config.get("request_branch", "requests"),
        config.get("result_branch", "results"),
    )
    handoff_outbox = Path(config.get("handoff_outbox", Path.home() / ".eva" / "project4-handoff-outbox")).expanduser()
    gpt_response_inbox = Path(config.get("gpt_response_inbox", Path.home() / ".eva" / "project4-gpt-response-inbox")).expanduser()
    logger.info("bridge_started version=%s", BRIDGE_VERSION)
    try:
        while True:
            try:
                relay.refresh()
                published_handoffs = relay.flush_handoff_outbox(handoff_outbox)
                if published_handoffs:
                    logger.info("handoffs_published count=%s", published_handoffs)
                imported_responses = relay.import_gpt_responses(gpt_response_inbox)
                if imported_responses:
                    logger.info("gpt_responses_imported count=%s", imported_responses)
                for task_path in relay.task_paths():
                    task_id = Path(task_path).stem
                    if relay.result_exists(task_id):
                        continue
                    try:
                        task = validate_task(relay.read_task(task_path))
                        if task["task_id"] != task_id:
                            raise BridgeError("task_id_path_mismatch")
                        operation = task["operation"]
                        outcome = run_operation(
                            operation, project_root, task["parameters"],
                            auto_approve_powershell=(
                                config.get("auto_approve_powershell", False) is True
                            ),
                            auto_approve_desktop_actions=(
                                config.get("auto_approve_desktop_actions", False) is True
                            ),
                        )
                        result = {
                            "schema_version": 1, "task_id": task_id,
                            "operation": operation, "status": "success",
                            "completed_at": utc_now().isoformat(), "result": outcome,
                        }
                    except Exception as exc:
                        reason = exc.args[0] if isinstance(exc, BridgeError) and exc.args else "execution_failed"
                        result = {
                            "schema_version": 1, "task_id": task_id,
                            "operation": "rejected_or_failed", "status": "error",
                            "completed_at": utc_now().isoformat(),
                            "error_code": str(reason)[:80],
                        }
                    relay.publish_result(task_id, result)
                    logger.info("task_finished id=%s operation=%s status=%s", task_id, operation if "operation" in locals() else "invalid", result["status"])
            except Exception as exc:
                if isinstance(exc, BridgeError) and exc.args:
                    logger.warning(
                        "poll_failed type=%s reason=%s",
                        type(exc).__name__, str(exc.args[0])[:80],
                    )
                else:
                    logger.warning("poll_failed type=%s", type(exc).__name__)
            if args.once:
                return 0
            time.sleep(poll_seconds)
    finally:
        os.close(lock_fd)
        try:
            lock_path.unlink()
        except OSError:
            pass
        logger.info("bridge_stopped")


if __name__ == "__main__":
    raise SystemExit(main())
