#!/usr/bin/env python3
"""Outbound-only task bridge for Slobodna EVA.

The bridge polls a PRIVATE GitHub relay repository over Git. It accepts fixed
verification operations and an optional, locally enabled PowerShell operation.
Remote PowerShell is disabled unless local configuration explicitly opts in.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import datetime as dt
import hashlib
import json
import logging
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

BRIDGE_VERSION = "0.3.1"
TASK_ID_RE = re.compile(r"^[a-f0-9]{32}$")
ALLOWED_OPERATIONS = {
    "health_check", "powershell_diagnostics", "ollama_list",
    "ollama_running", "run_project_tests", "compile_project", "powershell_exec",
}
POWERSHELL_MAX_SCRIPT_BYTES = 16_384
POWERSHELL_MAX_OUTPUT_CHARS = 12_000
POWERSHELL_TIMEOUT_SECONDS = 120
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


def validate_task(raw: str) -> dict[str, Any]:
    if len(raw.encode("utf-8")) > 32_768:
        raise BridgeError("task_too_large")
    try:
        task = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise BridgeError("invalid_json") from exc
    required = {
        "schema_version", "task_id", "created_at", "expires_at",
        "operation", "parameters",
    }
    if not isinstance(task, dict) or set(task) != required:
        raise BridgeError("invalid_task_schema")
    schema_version = task["schema_version"]
    if type(schema_version) is not int or schema_version not in (1, 2):
        raise BridgeError("unsupported_schema_version")
    task_id = task["task_id"]
    if not isinstance(task_id, str) or not TASK_ID_RE.fullmatch(task_id):
        raise BridgeError("invalid_task_id")
    operation = task["operation"]
    if not isinstance(operation, str) or operation not in ALLOWED_OPERATIONS:
        raise BridgeError("operation_not_allowed")
    parameters = task["parameters"]
    if not isinstance(parameters, dict):
        raise BridgeError("parameters_not_supported")
    if operation == "powershell_exec":
        if schema_version == 1:
            if set(parameters) != {"script"}:
                raise BridgeError("invalid_powershell_parameters")
            script = parameters["script"]
            timeout_seconds = POWERSHELL_TIMEOUT_SECONDS
        else:
            if set(parameters) != {"script_base64", "sha256", "timeout_seconds"}:
                raise BridgeError("invalid_powershell_parameters")
            encoded = parameters["script_base64"]
            digest = parameters["sha256"]
            timeout_seconds = parameters["timeout_seconds"]
            if not isinstance(encoded, str) or len(encoded) > ((POWERSHELL_MAX_SCRIPT_BYTES + 2) // 3) * 4:
                raise BridgeError("invalid_powershell_script")
            if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
                raise BridgeError("invalid_powershell_digest")
            if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= POWERSHELL_TIMEOUT_SECONDS:
                raise BridgeError("invalid_powershell_timeout")
            try:
                script_bytes = base64.b64decode(encoded, validate=True)
            except (ValueError, binascii.Error):
                raise BridgeError("invalid_powershell_script_encoding") from None
            if hashlib.sha256(script_bytes).hexdigest() != digest:
                raise BridgeError("powershell_script_hash_mismatch")
            try:
                script = script_bytes.decode("utf-8")
            except UnicodeDecodeError:
                raise BridgeError("powershell_script_encoding_must_be_utf8") from None
            parameters.clear()
            parameters.update({"script": script, "timeout_seconds": timeout_seconds})
        if not isinstance(script, str) or not script.strip() or "\x00" in script:
            raise BridgeError("invalid_powershell_script")
        if len(script.encode("utf-8")) > POWERSHELL_MAX_SCRIPT_BYTES:
            raise BridgeError("powershell_script_too_large")
    elif parameters:
        raise BridgeError("parameters_not_supported")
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


def validate_handoff_event(raw: str) -> dict[str, Any]:
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > 8192:
        raise BridgeError("handoff_event_too_large")
    try:
        event = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise BridgeError("invalid_handoff_json") from exc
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
    if expires <= now:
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
    *, allow_remote_powershell: bool = False,
) -> dict[str, Any]:
    started = time.monotonic()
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
    elif operation == "powershell_exec":
        if not allow_remote_powershell:
            raise BridgeError("remote_powershell_disabled")
        script = (parameters or {}).get("script")
        timeout_seconds = (parameters or {}).get("timeout_seconds", POWERSHELL_TIMEOUT_SECONDS)
        if not isinstance(script, str) or not script.strip() or len(script.encode("utf-8")) > POWERSHELL_MAX_SCRIPT_BYTES:
            raise BridgeError("invalid_powershell_script")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= POWERSHELL_TIMEOUT_SECONDS:
            raise BridgeError("invalid_powershell_timeout")
        executable = _powershell_executable()
        temporary_name = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8-sig", suffix=".ps1",
                prefix="eva-remote-", delete=False, newline="\n",
            ) as handle:
                handle.write(script)
                temporary_name = handle.name
            try:
                completed = _run(
                    [executable, "-NoLogo", "-NoProfile", "-NonInteractive",
                     "-ExecutionPolicy", "Bypass", "-File", temporary_name],
                    timeout=timeout_seconds,
                )
            except subprocess.TimeoutExpired as exc:
                raise BridgeError("powershell_execution_timeout") from exc
            output = (completed.stdout or "")
            error_output = (completed.stderr or "")
            combined = output
            if error_output:
                combined += ("\n" if combined else "") + "[stderr]\n" + error_output
            if len(combined) > POWERSHELL_MAX_OUTPUT_CHARS:
                combined = combined[:POWERSHELL_MAX_OUTPUT_CHARS] + "\n[output truncated]"
            result = {
                "exit_code": int(completed.returncode),
                "output": combined,
                "timed_out": False,
            }
        finally:
            if temporary_name:
                try:
                    Path(temporary_name).unlink(missing_ok=True)
                except OSError:
                    pass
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
        self, path: Path, remote: str, *, requests_branch: str = "requests-v2",
        task_results_branch: str = "results-v2", events_branch: str = "results",
    ):
        self.path = path
        self.remote = remote
        self.requests_branch = requests_branch
        self.task_results_branch = task_results_branch
        self.events_branch = events_branch
        for branch in (requests_branch, task_results_branch, events_branch):
            if not re.fullmatch(r"[A-Za-z0-9._/-]{1,128}", branch) or branch.startswith("-") or ".." in branch:
                raise BridgeError("invalid_relay_branch")
        if not (path / ".git").is_dir():
            raise BridgeError("relay_repository_not_initialized")

    def _switch_and_update(self, branch: str) -> None:
        local = _run(["git", "-C", str(self.path), "branch", "--list", branch], timeout=20)
        if local.returncode:
            raise BridgeError("git_branch_lookup_failed")
        if local.stdout.strip():
            git(self.path, "switch", branch)
        else:
            git(self.path, "switch", "--track", "-c", branch, f"origin/{branch}")
        git(self.path, "pull", "--ff-only", self.remote, branch)

    def refresh(self) -> None:
        for branch in dict.fromkeys((self.requests_branch, self.task_results_branch, self.events_branch)):
            git(self.path, "fetch", "--no-tags", self.remote,
                f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
        self._switch_and_update(self.events_branch)

    def task_paths(self) -> list[str]:
        listing = git(self.path, "ls-tree", "-r", "--name-only", f"origin/{self.requests_branch}")
        return sorted(
            item for item in listing.splitlines()
            if re.fullmatch(r"tasks/[a-f0-9]{32}\.json", item)
        )

    def result_exists(self, task_id: str) -> bool:
        completed = _run(
            ["git", "-C", str(self.path), "cat-file", "-e",
             f"origin/{self.task_results_branch}:results/{task_id}.json"],
            timeout=20,
        )
        return completed.returncode == 0

    def read_task(self, path: str) -> str:
        return git(self.path, "show", f"origin/{self.requests_branch}:{path}")

    def publish_handoff_event(self, event: dict[str, Any]) -> None:
        event_id = event["event_id"]
        relative = f"events/{event_id}.json"
        existing = _run(
            ["git", "-C", str(self.path), "cat-file", "-e",
             f"origin/{self.events_branch}:{relative}"],
            timeout=20,
        )
        if existing.returncode == 0:
            try:
                remote_event = json.loads(git(self.path, "show", f"origin/{self.events_branch}:{relative}"))
            except (BridgeError, json.JSONDecodeError):
                raise BridgeError("existing_handoff_invalid") from None
            if remote_event != event:
                raise BridgeError("handoff_event_collision")
            return
        events_dir = self.path / "events"
        events_dir.mkdir(exist_ok=True)
        target = self.path / relative
        payload = json.dumps(event, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        if target.exists() and target.read_text(encoding="utf-8") != payload:
            raise BridgeError("handoff_event_collision")
        if not target.exists():
            temporary = target.with_suffix(".tmp")
            temporary.write_text(payload, encoding="utf-8")
            os.replace(temporary, target)
        git(self.path, "add", "--", relative)
        staged = _run(["git", "-C", str(self.path), "diff", "--cached", "--quiet"], timeout=20)
        if staged.returncode not in (0, 1):
            raise BridgeError("handoff_stage_check_failed")
        if staged.returncode == 1:
            git(self.path, "commit", "-m", f"Publish EVA development handoff {event_id}")
        try:
            git(self.path, "push", self.remote, self.events_branch)
        except BridgeError:
            git(self.path, "pull", "--rebase", self.remote, self.events_branch)
            git(self.path, "push", self.remote, self.events_branch)

    def flush_handoff_outbox(self, outbox: Path) -> int:
        if not outbox.is_dir():
            return 0
        published = 0
        for path in sorted(outbox.glob("*.json"))[:100]:
            try:
                raw = path.read_text(encoding="utf-8")
                event = validate_handoff_event(raw)
                if path.stem != event["event_id"]:
                    raise BridgeError("handoff_filename_mismatch")
                self.publish_handoff_event(event)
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
        """Import only correlated, hash-verified GPT responses into EVA's local inbox."""
        listing = git(self.path, "ls-tree", "-r", "--name-only", f"origin/{self.events_branch}")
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
            if target.exists() or (inbox / "processed" / target.name).exists():
                continue
            try:
                receipt = json.loads(git(self.path, "show", f"origin/{self.events_branch}:{relative}"))
                required = {
                    "schema_version", "event_id", "correlation_id", "status",
                    "recorded_at", "response_received_at", "response_sha256", "response_text",
                }
                if not isinstance(receipt, dict) or set(receipt) != required:
                    raise BridgeError("invalid_gpt_response_receipt")
                if type(receipt["schema_version"]) is not int or receipt["schema_version"] != 1:
                    raise BridgeError("invalid_gpt_response_schema")
                if receipt["event_id"] != event_id or receipt["status"] != "response_received":
                    raise BridgeError("gpt_response_not_verified")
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
                fd, temporary_name = tempfile.mkstemp(prefix=".gpt-response-", suffix=".tmp", dir=inbox)
                try:
                    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                        json.dump(receipt, handle, ensure_ascii=False, sort_keys=True, indent=2)
                        handle.write("\n")
                        handle.flush()
                        os.fsync(handle.fileno())
                    if target.exists():
                        existing = json.loads(target.read_text(encoding="utf-8"))
                        if existing != receipt:
                            raise BridgeError("gpt_response_inbox_conflict")
                    else:
                        os.replace(temporary_name, target)
                        imported += 1
                finally:
                    try:
                        os.unlink(temporary_name)
                    except FileNotFoundError:
                        pass
            except (BridgeError, json.JSONDecodeError, OSError) as exc:
                reason = exc.args[0] if isinstance(exc, BridgeError) and exc.args else "invalid_gpt_response"
                logging.getLogger("eva_local_bridge").warning(
                    "gpt_response_rejected event=%s reason=%s", event_id, str(reason)[:80]
                )
        return imported

    def publish_result(self, task_id: str, value: dict[str, Any]) -> None:
        # Task results use their own v2 branch. Handoff events and GPT receipts
        # deliberately remain on events_branch; never mix the two protocols.
        self._switch_and_update(self.task_results_branch)
        try:
            results_dir = self.path / "results"
            results_dir.mkdir(exist_ok=True)
            target = results_dir / f"{task_id}.json"
            temporary = target.with_suffix(".tmp")
            temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(temporary, target)
            relative = f"results/{task_id}.json"
            git(self.path, "add", "--", relative)
            staged = _run(["git", "-C", str(self.path), "diff", "--cached", "--quiet", "--", relative], timeout=20)
            if staged.returncode == 1:
                git(self.path, "-c", "user.name=EVA Local Bridge",
                    "-c", "user.email=eva-local-bridge@users.noreply.github.com",
                    "commit", "-m", f"Record local bridge result {task_id}")
            elif staged.returncode != 0:
                raise BridgeError("result_stage_check_failed")
            try:
                git(self.path, "push", self.remote, self.task_results_branch)
            except BridgeError:
                # A concurrent publisher may advance results-v2 after refresh.
                # Rebase the already-created local receipt, then retry once.
                git(self.path, "pull", "--rebase", self.remote, self.task_results_branch)
                git(self.path, "push", self.remote, self.task_results_branch)
        finally:
            git(self.path, "switch", self.events_branch)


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
    config = json.loads(args.config.read_text(encoding="utf-8-sig"))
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
        requests_branch=config.get("requests_branch", "requests-v2"),
        task_results_branch=config.get("task_results_branch", "results-v2"),
        events_branch=config.get("events_branch", "results"),
    )
    handoff_outbox = Path(config.get("handoff_outbox", Path.home() / ".eva" / "project4-handoff-outbox")).expanduser().resolve()
    gpt_response_inbox = Path(config.get("gpt_response_inbox", Path.home() / ".eva" / "project4-gpt-response-inbox")).expanduser().resolve()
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
                            allow_remote_powershell=config.get("allow_remote_powershell") is True,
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
                    logger.info("task_finished id=%s status=%s", task_id, result["status"])
            except Exception as exc:
                reason = exc.args[0] if isinstance(exc, BridgeError) and exc.args else "unexpected_error"
                logger.warning("poll_failed type=%s reason=%s", type(exc).__name__, str(reason)[:80])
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
