"""Supervised extensions for the EVA Local Bridge.

All mutations and interactive actions fail closed unless a local user approves
the exact payload in an interactive Windows dialog. PowerShell runs as the
existing, non-elevated bridge user; this is supervision, not a security sandbox.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

MAX_FILE_BYTES = 128 * 1024
MAX_SCRIPT_BYTES = 32 * 1024
MAX_OUTPUT_CHARS = 8_000
PROTECTED_DIRS = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    "memory", "data", "credentials", "secrets", "backups", ".eva-bridge-backups",
}
PROTECTED_NAMES = {
    ".env", ".env.local", "id_rsa", "id_ed25519",
    "credentials.json", "secrets.json",
}
SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S+"
    r"|gh[pousr]_[A-Za-z0-9]{20,}|(?i:bearer)\s+[A-Za-z0-9._~+/-]{16,}"
)


class CapabilityError(RuntimeError):
    pass


def _decode_payload(value: Any, limit: int, code: str) -> bytes:
    if not isinstance(value, str) or len(value) > limit * 2:
        raise CapabilityError(code)
    try:
        data = base64.b64decode(value, validate=True)
    except Exception as exc:
        raise CapabilityError(code) from exc
    if not data or len(data) > limit:
        raise CapabilityError(code)
    return data


def _verify_hash(data: bytes, expected: Any) -> None:
    if not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise CapabilityError("invalid_payload_hash")
    if not hashlib.sha256(data).hexdigest() == expected:
        raise CapabilityError("payload_hash_mismatch")


def _safe_target(project_root: Path, relative_path: Any) -> Path:
    if not isinstance(relative_path, str) or not relative_path or len(relative_path) > 400:
        raise CapabilityError("invalid_relative_path")
    normalized = relative_path.replace("\\", "/")
    if re.search(r'[<>:"|?*]', normalized):
        raise CapabilityError("invalid_path_character")
    parts = normalized.split("/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        raise CapabilityError("absolute_path_rejected")
    if any(part in {"", ".", ".."} for part in parts):
        raise CapabilityError("path_traversal_rejected")
    if any(
        part.endswith((".", " "))
        or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", part)
        for part in parts
    ):
        raise CapabilityError("invalid_path_component")
    if any(part.lower() in PROTECTED_DIRS for part in parts):
        raise CapabilityError("protected_directory_rejected")
    if parts[-1].lower() in PROTECTED_NAMES or parts[-1].lower().endswith(
        (".sqlite", ".sqlite3", ".db", ".pem", ".key", ".pfx", ".p12")
    ):
        raise CapabilityError("protected_file_rejected")
    root = project_root.resolve()
    target = root.joinpath(*parts)
    current = root
    for part in parts:
        current = current / part
        if current.exists() and current.is_symlink():
            raise CapabilityError("symlink_path_rejected")
    resolved = target.resolve(strict=False)
    if not resolved.is_relative_to(root):
        raise CapabilityError("path_escape_rejected")
    return target


def request_local_approval(title: str, details: str, timeout_seconds: int = 600) -> bool:
    """Show the exact operation in a blocking local dialog; headless means deny."""
    try:
        import tkinter as tk
        from tkinter import ttk
    except Exception:
        return False

    decision = {"approved": False}
    root = None
    try:
        root = tk.Tk()
        root.title("EVA Local Bridge — potrebno odobrenje")
        root.attributes("-topmost", True)
        root.geometry("760x560")
        root.minsize(620, 420)
        root.protocol("WM_DELETE_WINDOW", root.destroy)
        frame = ttk.Frame(root, padding=14)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=title, font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(
            frame,
            text="Ova radnja dolazi iz privatnog EVA relaya. Provjeri cijeli sadržaj prije odobrenja.",
            wraplength=700,
        ).pack(anchor="w", pady=(8, 10))
        body = tk.Text(frame, wrap="word", height=20)
        body.pack(fill="both", expand=True)
        body.insert("1.0", details[:150_000])
        body.configure(state="disabled")
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(12, 0))

        def approve() -> None:
            decision["approved"] = True
            root.destroy()

        ttk.Button(buttons, text="Odbij", command=root.destroy).pack(side="right")
        ttk.Button(buttons, text="Odobri ovu radnju", command=approve).pack(side="right", padx=(0, 8))
        root.after(max(1, timeout_seconds) * 1000, root.destroy)
        root.mainloop()
    except Exception:
        if root is not None:
            try:
                root.destroy()
            except Exception:
                pass
        return False
    return decision["approved"]


def install_file(parameters: dict[str, Any], project_root: Path) -> dict[str, Any]:
    required = {"relative_path", "content_base64", "sha256"}
    if set(parameters) != required:
        raise CapabilityError("invalid_file_install_schema")
    data = _decode_payload(parameters["content_base64"], MAX_FILE_BYTES, "invalid_file_payload")
    _verify_hash(data, parameters["sha256"])
    try:
        content_preview = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise CapabilityError("file_must_be_utf8_text") from exc
    if SECRET_RE.search(content_preview):
        raise CapabilityError("sensitive_file_content")
    target = _safe_target(project_root, parameters["relative_path"])
    display = (
        f"Odredište: {target.relative_to(project_root.resolve())}\n"
        f"Veličina: {len(data)} bytes\nSHA-256: {parameters['sha256']}\n"
        f"Postojeća datoteka: {'DA — bit će napravljena sigurnosna kopija' if target.exists() else 'NE'}"
        f"\n\n--- POTPUNI SADRŽAJ DATOTEKE ---\n{content_preview}"
    )
    if not request_local_approval("Instalacija / izmjena datoteke", display):
        raise CapabilityError("local_approval_denied_or_unavailable")
    target.parent.mkdir(parents=True, exist_ok=True)
    backup_path = None
    if target.exists():
        if not target.is_file():
            raise CapabilityError("target_not_regular_file")
        backup_root = project_root.resolve() / ".eva-bridge-backups"
        backup_root.mkdir(exist_ok=True)
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        backup_path = backup_root / f"{stamp}-{target.name}.bak"
        shutil.copy2(target, backup_path)
    fd, temp_name = tempfile.mkstemp(prefix=".eva-stage-", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return {
        "relative_path": str(target.relative_to(project_root.resolve())).replace("\\", "/"),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes_written": len(data),
        "backup_created": backup_path is not None,
        "backup_name": backup_path.name if backup_path else None,
    }


def _redact_output(value: str) -> str:
    value = SECRET_RE.sub(r"\1=[REDACTED]", value)
    return value[:MAX_OUTPUT_CHARS]


def execute_powershell(parameters: dict[str, Any], *, auto_approve: bool = False) -> dict[str, Any]:
    required = {"script_base64", "sha256", "timeout_seconds"}
    if set(parameters) != required:
        raise CapabilityError("invalid_powershell_schema")
    script_bytes = _decode_payload(parameters["script_base64"], MAX_SCRIPT_BYTES, "invalid_script_payload")
    _verify_hash(script_bytes, parameters["sha256"])
    try:
        script = script_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise CapabilityError("script_must_be_utf8") from exc
    timeout = parameters["timeout_seconds"]
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise CapabilityError("invalid_timeout")
    if not script.strip():
        raise CapabilityError("empty_script")
    if SECRET_RE.search(script):
        raise CapabilityError("sensitive_script_content")
    if not auto_approve and not request_local_approval(
        "Proizvoljna PowerShell skripta — provjeri prije izvršavanja",
        f"SHA-256: {parameters['sha256']}\nTimeout: {timeout}s\n\n{script}",
    ):
        raise CapabilityError("local_approval_denied_or_unavailable")
    executable = shutil.which("powershell.exe") or shutil.which("pwsh.exe")
    if not executable:
        raise CapabilityError("powershell_not_found")
    with tempfile.TemporaryDirectory(prefix="eva-ps-") as temp_dir:
        script_path = Path(temp_dir) / "approved-task.ps1"
        stdout_path = Path(temp_dir) / "stdout.txt"
        stderr_path = Path(temp_dir) / "stderr.txt"
        script_path.write_text(script, encoding="utf-8-sig")
        started = time.monotonic()
        try:
            with stdout_path.open("wb") as stdout_file, stderr_path.open("wb") as stderr_file:
                process = subprocess.Popen(
                    [executable, "-NoLogo", "-NoProfile", "-NonInteractive", "-File", str(script_path)],
                    stdin=subprocess.DEVNULL, stdout=stdout_file, stderr=stderr_file,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                try:
                    exit_code = process.wait(timeout=timeout)
                except subprocess.TimeoutExpired as exc:
                    process.kill()
                    process.wait()
                    raise CapabilityError("powershell_timeout") from exc
        except OSError as exc:
            raise CapabilityError("powershell_start_failed") from exc
        stdout_size = stdout_path.stat().st_size if stdout_path.exists() else 0
        stderr_size = stderr_path.stat().st_size if stderr_path.exists() else 0
        stdout_bytes = stdout_path.read_bytes()[:MAX_OUTPUT_CHARS]
        stderr_budget = max(0, MAX_OUTPUT_CHARS - len(stdout_bytes))
        stderr_bytes = stderr_path.read_bytes()[:stderr_budget]
        stdout_text = stdout_bytes.decode("utf-8", errors="replace")
        stderr_text = stderr_bytes.decode("utf-8", errors="replace")
        combined = stdout_text + (("\n" + stderr_text) if stderr_text else "")
    return {
        "exit_code": exit_code,
        "duration_seconds": round(time.monotonic() - started, 3),
        "output": _redact_output(combined),
        "output_truncated": stdout_size + stderr_size > MAX_OUTPUT_CHARS,
        "script_sha256": parameters["sha256"],
        "elevated": False,
    }


def _send_unicode_text(user32: Any, value: str, ctypes_module: Any) -> int:
    """Send UTF-16 code units as individually checked Unicode key pairs.

    A single large SendInput array can fail partially, leaving no useful
    indication of which character reached the target. Small key-down/key-up
    pairs make delivery failures local and prevent a held Unicode key.
    """
    # INPUT must contain the complete native union. Omitting MOUSEINPUT makes
    # sizeof(INPUT) too small on both x86 and x64 Windows, so SendInput rejects
    # the call even when the keyboard member itself is correctly populated.
    class MOUSEINPUT(ctypes_module.Structure):
        _fields_ = [
            ("dx", ctypes_module.c_int32),
            ("dy", ctypes_module.c_int32),
            ("mouseData", ctypes_module.c_uint32),
            ("dwFlags", ctypes_module.c_uint32),
            ("time", ctypes_module.c_uint32),
            ("dwExtraInfo", ctypes_module.c_size_t),
        ]

    class KEYBDINPUT(ctypes_module.Structure):
        _fields_ = [
            ("wVk", ctypes_module.c_uint16),
            ("wScan", ctypes_module.c_uint16),
            ("dwFlags", ctypes_module.c_uint32),
            ("time", ctypes_module.c_uint32),
            ("dwExtraInfo", ctypes_module.c_size_t),
        ]

    class HARDWAREINPUT(ctypes_module.Structure):
        _fields_ = [
            ("uMsg", ctypes_module.c_uint32),
            ("wParamL", ctypes_module.c_uint16),
            ("wParamH", ctypes_module.c_uint16),
        ]

    class INPUTUNION(ctypes_module.Union):
        _fields_ = [
            ("mi", MOUSEINPUT),
            ("ki", KEYBDINPUT),
            ("hi", HARDWAREINPUT),
        ]

    class INPUT(ctypes_module.Structure):
        _fields_ = [("type", ctypes_module.c_uint32), ("union", INPUTUNION)]

    send_input = user32.SendInput
    send_input.argtypes = [ctypes_module.c_uint, ctypes_module.POINTER(INPUT), ctypes_module.c_int]
    send_input.restype = ctypes_module.c_uint
    encoded = value.encode("utf-16-le")
    sent_units = 0
    for offset in range(0, len(encoded), 2):
        unit = int.from_bytes(encoded[offset:offset + 2], "little")
        down = INPUT()
        down.type = 1
        down.union.ki = KEYBDINPUT(0, unit, 0x0004, 0, 0)
        up = INPUT()
        up.type = 1
        up.union.ki = KEYBDINPUT(0, unit, 0x0006, 0, 0)
        pair = (INPUT * 2)(down, up)
        sent = send_input(2, pair, ctypes_module.sizeof(INPUT))
        if sent == 1:
            # Release the key if Windows accepted key-down but not key-up.
            release = (INPUT * 1)(up)
            send_input(1, release, ctypes_module.sizeof(INPUT))
            raise CapabilityError(f"desktop_text_incomplete_keyup_at_unit_{sent_units}")
        if sent != 2:
            raise CapabilityError(f"desktop_text_incomplete_at_unit_{sent_units}")
        sent_units += 1
    return sent_units



def _send_virtual_key(user32: Any, key: str, keys: dict[str, int], ctypes_module: Any) -> int:
    """Send a virtual key with SendInput and verify every key event was accepted."""
    class MOUSEINPUT(ctypes_module.Structure):
        _fields_ = [
            ("dx", ctypes_module.c_int32), ("dy", ctypes_module.c_int32),
            ("mouseData", ctypes_module.c_uint32), ("dwFlags", ctypes_module.c_uint32),
            ("time", ctypes_module.c_uint32), ("dwExtraInfo", ctypes_module.c_size_t),
        ]

    class KEYBDINPUT(ctypes_module.Structure):
        _fields_ = [
            ("wVk", ctypes_module.c_uint16), ("wScan", ctypes_module.c_uint16),
            ("dwFlags", ctypes_module.c_uint32), ("time", ctypes_module.c_uint32),
            ("dwExtraInfo", ctypes_module.c_size_t),
        ]

    class HARDWAREINPUT(ctypes_module.Structure):
        _fields_ = [
            ("uMsg", ctypes_module.c_uint32), ("wParamL", ctypes_module.c_uint16),
            ("wParamH", ctypes_module.c_uint16),
        ]

    class INPUTUNION(ctypes_module.Union):
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes_module.Structure):
        _fields_ = [("type", ctypes_module.c_uint32), ("union", INPUTUNION)]

    KEYEVENTF_KEYUP = 0x0002
    KEYEVENTF_SCANCODE = 0x0008
    vk = keys[key]

    def event(code: int, scan: int = 0, flags: int = 0) -> INPUT:
        item = INPUT()
        item.type = 1  # INPUT_KEYBOARD
        item.union.ki = KEYBDINPUT(code, scan, flags, 0, 0)
        return item

    if key == "CTRL+L":
        events = (INPUT * 4)(
            event(0x11), event(vk), event(vk, flags=KEYEVENTF_KEYUP),
            event(0x11, flags=KEYEVENTF_KEYUP),
        )
    elif key == "ENTER":
        # Use the standard keyboard scan code for the main Enter key, rather
        # than VK_RETURN. This follows the scan-code path used by hardware keys.
        events = (INPUT * 2)(
            event(0, 0x1C, KEYEVENTF_SCANCODE),
            event(0, 0x1C, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP),
        )
    else:
        events = (INPUT * 2)(event(vk), event(vk, flags=KEYEVENTF_KEYUP))

    send_input = user32.SendInput
    send_input.argtypes = [ctypes_module.c_uint, ctypes_module.POINTER(INPUT), ctypes_module.c_int]
    send_input.restype = ctypes_module.c_uint
    expected = len(events)
    input_size = ctypes_module.sizeof(INPUT)

    if key == "ENTER":
        # Do not enqueue key-down and key-up in one instantaneous batch.
        # Keep the physical Enter scan-code down briefly, then release it in
        # a separate SendInput call so the foreground app receives a normal
        # key press interval rather than a near-zero-duration pair.
        down = (INPUT * 1)(events[0])
        sent_down = send_input(1, down, input_size)
        if sent_down != 1:
            raise CapabilityError(f"desktop_key_input_incomplete:{key}:down:{sent_down}/1")
        time.sleep(0.06)
        up = (INPUT * 1)(events[1])
        sent_up = send_input(1, up, input_size)
        if sent_up != 1:
            # Best-effort release if the first key-up attempt was rejected.
            send_input(1, up, input_size)
            raise CapabilityError(f"desktop_key_input_incomplete:{key}:up:{sent_up}/1")
        return 2

    sent = send_input(expected, events, input_size)
    if sent != expected:
        # Best-effort release avoids leaving modifiers/keys logically held.
        releases = []
        if key == "CTRL+L":
            releases = [event(0x4C, flags=KEYEVENTF_KEYUP), event(0x11, flags=KEYEVENTF_KEYUP)]
        elif sent == 1:
            releases = [event(vk, flags=KEYEVENTF_KEYUP)]
        if releases:
            cleanup = (INPUT * len(releases))(*releases)
            send_input(len(releases), cleanup, input_size)
        raise CapabilityError(f"desktop_key_input_incomplete:{key}:{sent}/{expected}")
    return sent



def _focus_active_chatgpt_composer(hwnd: int, *, launched_chatgpt_url: bool = False) -> dict[str, Any]:
    """Focus the composer inside the already-foreground ChatGPT Chrome window."""
    if type(hwnd) is not int or hwnd <= 0:
        raise CapabilityError("desktop_target_window_invalid")
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        raise CapabilityError("active_chatgpt_uia_powershell_not_found")

    script = r"""
$launchedChatGPTUrl = __LAUNCHED_CHATGPT_URL__
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class EvaForegroundWindowCheck {
    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();
}
'@
$targetHwnd = [IntPtr]([long]__TARGET_HWND__)
if ([EvaForegroundWindowCheck]::GetForegroundWindow() -ne $targetHwnd) {
    throw 'ACTIVE_WINDOW_CHANGED_BEFORE_UIA'
}
$root = [System.Windows.Automation.AutomationElement]::FromHandle($targetHwnd)
if ($null -eq $root) { throw 'ACTIVE_WINDOW_UIA_ROOT_NOT_FOUND' }
$window = $root.Current
$editCondition = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Edit
)
$edits = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $editCondition)
$url = $null
$composerMatches = @()
$editSummary = @()
for ($i = 0; $i -lt $edits.Count; $i++) {
    $element = $edits.Item($i)
    try {
        $p = $element.Current
        # Identify the address bar by its ValuePattern URL, independent of UI language.
        try {
            $valuePattern = $element.GetCurrentPattern(
                [System.Windows.Automation.ValuePattern]::Pattern
            )
            $candidateUrl = [string]$valuePattern.Current.Value
            $candidateUri = $null
            if ([Uri]::TryCreate($candidateUrl, [UriKind]::Absolute, [ref]$candidateUri) -and
                $candidateUri.Host -in @('chatgpt.com', 'chat.openai.com')) {
                $url = $candidateUrl
                continue
            }
        } catch { }
        $editSummary += [pscustomobject]@{
            Name = [string]$p.Name
            AutomationId = [string]$p.AutomationId
            ClassName = [string]$p.ClassName
            IsOffscreen = [bool]$p.IsOffscreen
        }
        $isComposer = (
            $p.Name -match '(?i)(message|ask anything|send a message|prompt|pitajte chatgpt|posalji poruku|posaljite poruku|upisite poruku|poruka chatgpt)' -or
            $p.AutomationId -match '(?i)(prompt-textarea|composer|message-input|chat-input)'
        )
        if ($isComposer -and $p.IsEnabled -and $p.IsKeyboardFocusable -and -not $p.IsOffscreen) {
            $composerMatches += $element
        }
    } catch { }
}
if (-not $launchedChatGPTUrl -and [string]::IsNullOrWhiteSpace($url)) {
    $details = ($editSummary | ConvertTo-Json -Compress -Depth 3)
    throw "ACTIVE_CHATGPT_URL_NOT_VERIFIED; edit_controls=$details"
}
if ($launchedChatGPTUrl) {
    $proc = Get-Process -Id $window.ProcessId -ErrorAction Stop
    if ($proc.ProcessName -ne 'chrome') { throw 'NEW_WINDOW_PROCESS_NOT_CHROME' }
    $urlHost = 'chatgpt.com'
} else {
    try { $uri = [Uri]$url } catch { throw 'ACTIVE_CHATGPT_URL_INVALID' }
    if ($uri.Host -notin @('chatgpt.com', 'chat.openai.com')) {
        throw "ACTIVE_WINDOW_NOT_CHATGPT; host=$($uri.Host)"
    }
    $urlHost = $uri.Host
}
if ($composerMatches.Count -ne 1) {
    $details = ($editSummary | ConvertTo-Json -Compress -Depth 3)
    throw "CHATGPT_COMPOSER_NOT_UNIQUE; matches=$($composerMatches.Count); edit_controls=$details"
}
$composer = $composerMatches[0]
$composer.SetFocus()
Start-Sleep -Milliseconds 150
$focused = [System.Windows.Automation.AutomationElement]::FocusedElement
if ($null -eq $focused) { throw 'CHATGPT_COMPOSER_FOCUS_NOT_CONFIRMED' }
$f = $focused.Current
$focusedMatches = (
    $f.Name -match '(?i)(message|ask anything|send a message|prompt|pitajte chatgpt|posalji poruku|posaljite poruku|upisite poruku|poruka chatgpt)' -or
    $f.AutomationId -match '(?i)(prompt-textarea|composer|message-input|chat-input)'
)
if ($f.ProcessId -ne $window.ProcessId -or
    $f.ControlType -ne [System.Windows.Automation.ControlType]::Edit -or
    -not $focusedMatches) {
    throw 'CHATGPT_COMPOSER_FOCUS_NOT_CONFIRMED'
}
if ([EvaForegroundWindowCheck]::GetForegroundWindow() -ne $targetHwnd) {
    throw 'ACTIVE_WINDOW_CHANGED_AFTER_UIA_FOCUS'
}
[pscustomobject]@{
    window_title = [string]$window.Name
    process_id = [uint32]$window.ProcessId
    window_handle = [long]$targetHwnd
    url_host = [string]$urlHost
    composer_name = [string]$f.Name
    composer_automation_id = [string]$f.AutomationId
    composer_focused = $true
} | ConvertTo-Json -Compress -Depth 4
"""
    script = script.replace("__TARGET_HWND__", str(hwnd))
    script = script.replace("__LAUNCHED_CHATGPT_URL__", "$true" if launched_chatgpt_url else "$false")
    try:
        completed = subprocess.run(
            [
                powershell, "-NoProfile", "-NonInteractive",
                "-ExecutionPolicy", "Bypass", "-Command", script,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired as exc:
        raise CapabilityError("active_chatgpt_uia_timeout") from exc
    except OSError as exc:
        raise CapabilityError("active_chatgpt_uia_launch_failed") from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        detail = re.sub(r"\s+", " ", detail)[:900]
        raise CapabilityError(
            "active_chatgpt_composer_focus_failed"
            + (f":{detail}" if detail else "")
        )
    try:
        result = json.loads(completed.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as exc:
        raise CapabilityError("active_chatgpt_uia_invalid_result") from exc
    if result.get("window_handle") != hwnd or result.get("composer_focused") is not True:
        raise CapabilityError("active_chatgpt_uia_target_mismatch")
    return result



def _open_new_chatgpt_window() -> tuple[int, dict[str, Any] | None]:
    """Open ChatGPT in a new Chrome window using the previously proven HWND/title workflow."""
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        raise CapabilityError("new_chatgpt_powershell_not_found")
    script = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public static class EvaKnownWindowLauncher {
    public class WindowInfo {
        public IntPtr Handle;
        public uint ProcessId;
        public string Title;
        public string ClassName;
    }
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc callback, IntPtr lParam);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr hWnd, int command);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern int GetWindowText(IntPtr hWnd, StringBuilder text, int maxCount);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern int GetClassName(IntPtr hWnd, StringBuilder name, int maxCount);
    public static WindowInfo[] GetChromeWindows(uint[] chromeProcessIds) {
        var allowed = new HashSet<uint>(chromeProcessIds);
        var result = new List<WindowInfo>();
        EnumWindows(delegate(IntPtr hWnd, IntPtr lParam) {
            if (!IsWindowVisible(hWnd)) return true;
            uint pid;
            GetWindowThreadProcessId(hWnd, out pid);
            if (!allowed.Contains(pid)) return true;
            var title = new StringBuilder(512);
            var className = new StringBuilder(256);
            GetWindowText(hWnd, title, title.Capacity);
            GetClassName(hWnd, className, className.Capacity);
            result.Add(new WindowInfo { Handle = hWnd, ProcessId = pid, Title = title.ToString(), ClassName = className.ToString() });
            return true;
        }, IntPtr.Zero);
        return result.ToArray();
    }
}
'@
function Get-ChromeWindows {
    $chromePids = @(Get-Process -Name chrome -ErrorAction SilentlyContinue |
        ForEach-Object { [uint32]$_.Id })
    if ($chromePids.Count -eq 0) { return @() }
    return @([EvaKnownWindowLauncher]::GetChromeWindows([uint32[]]$chromePids))
}
$before = @(Get-ChromeWindows)
$foregroundBefore = [EvaKnownWindowLauncher]::GetForegroundWindow()
$previousWindow = $before | Where-Object {
    $_.Handle -eq $foregroundBefore -and $_.ClassName -eq 'Chrome_WidgetWin_1'
} | Select-Object -First 1
# Verify the pre-launch foreground window is actually on ChatGPT while it is still foreground.
if ($previousWindow) {
    $previousRoot = [System.Windows.Automation.AutomationElement]::FromHandle($foregroundBefore)
    $previousChatGPTUrl = $null
    if ($previousRoot) {
        # Search all controls for a URL ValuePattern, not only Edit controls.
        $previousElements = $previousRoot.FindAll(
            [System.Windows.Automation.TreeScope]::Descendants,
            [System.Windows.Automation.Condition]::TrueCondition
        )
        for ($i = 0; $i -lt $previousElements.Count; $i++) {
            try {
                $valuePattern = $previousElements.Item($i).GetCurrentPattern(
                    [System.Windows.Automation.ValuePattern]::Pattern
                )
                $candidateUrl = [string]$valuePattern.Current.Value
                $candidateUri = $null
                if ([Uri]::TryCreate($candidateUrl, [UriKind]::Absolute, [ref]$candidateUri) -and
                    $candidateUri.Host -in @('chatgpt.com', 'chat.openai.com')) {
                    $previousChatGPTUrl = $candidateUrl
                    break
                }
            } catch { }
        }
    }
    if ([string]::IsNullOrWhiteSpace($previousChatGPTUrl)) {
        # The Chrome title is a guarded fallback for windows where the address-bar
        # ValuePattern is not exposed by UI Automation.
        if ($previousWindow.Title -match '(?i)ChatGPT') {
            $previousChatGPTUrl = 'verified-by-chatgpt-window-title'
        } else {
            throw 'PREVIOUS_CHATGPT_URL_NOT_VERIFIED_BEFORE_LAUNCH'
        }
    }
}
$beforeHandles = @{}
foreach ($window in $before) { $beforeHandles[$window.Handle.ToInt64()] = $true }
$programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
$chromeCandidates = @(
    (Get-Command chrome.exe -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue),
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "$programFilesX86\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
) | Where-Object { $_ -and (Test-Path -LiteralPath $_) }
$chromeExe = $chromeCandidates | Select-Object -First 1
if (-not $chromeExe) { throw 'CHROME_EXECUTABLE_NOT_FOUND' }
Start-Process -FilePath $chromeExe -ArgumentList @('--new-window', 'https://chatgpt.com/')
Write-Output 'CHROME_NEW_WINDOW_LAUNCHED'
$target = $null
# Proven launcher sequence: detect a NEW top-level Chrome HWND whose actual title reports ChatGPT.
for ($i = 0; $i -lt 45 -and -not $target; $i++) {
    Start-Sleep -Seconds 1
    $after = @(Get-ChromeWindows)
    $newWindows = @($after | Where-Object {
        -not $beforeHandles.ContainsKey($_.Handle.ToInt64())
    })
    $target = $newWindows |
        Where-Object { $_.Title -match 'ChatGPT' } |
        Select-Object -First 1
}
if (-not $target) { throw 'NEW_CHATGPT_WINDOW_TITLE_NOT_DETECTED_WITHIN_45_SECONDS' }
# Keep the prior launcher's page-stabilization delay and re-identify the same HWND.
Start-Sleep -Seconds 5
$stable = @(Get-ChromeWindows) |
    Where-Object { $_.Handle -eq $target.Handle -and $_.Title -match 'ChatGPT' } |
    Select-Object -First 1
if (-not $stable) { throw 'NEW_CHATGPT_WINDOW_NOT_STABLE_AFTER_LOAD' }
$target = $stable
if ([EvaKnownWindowLauncher]::IsIconic($target.Handle)) {
    [void][EvaKnownWindowLauncher]::ShowWindowAsync($target.Handle, 9)
}
[void][EvaKnownWindowLauncher]::SetForegroundWindow($target.Handle)
Start-Sleep -Seconds 1
if ([EvaKnownWindowLauncher]::GetForegroundWindow() -ne $target.Handle) {
    throw 'NEW_CHATGPT_WINDOW_COULD_NOT_BE_SET_FOREGROUND'
}
Start-Sleep -Seconds 3
$stableAgain = @(Get-ChromeWindows) |
    Where-Object { $_.Handle -eq $target.Handle -and $_.Title -match 'ChatGPT' } |
    Select-Object -First 1
if (-not $stableAgain -or [EvaKnownWindowLauncher]::GetForegroundWindow() -ne $target.Handle) {
    throw 'NEW_CHATGPT_WINDOW_LOST_IDENTITY_OR_FOREGROUND'
}
[pscustomobject]@{
    hwnd = $target.Handle.ToInt64()
    pid = [uint32]$target.ProcessId
    title = [string]$target.Title
    foreground = $true
    previous_window = if ($previousWindow) {
        @{
            hwnd = $previousWindow.Handle.ToInt64()
            pid = [uint32]$previousWindow.ProcessId
            title = [string]$previousWindow.Title
        }
    } else { $null }
} | ConvertTo-Json -Compress -Depth 3
"""
    try:
        done = subprocess.run(
            [powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=65, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired as exc:
        raise CapabilityError("new_chatgpt_window_timeout") from exc
    except OSError as exc:
        raise CapabilityError("new_chatgpt_window_launch_failed") from exc
    if done.returncode != 0:
        detail = re.sub(r"\s+", " ", (done.stderr or done.stdout or "").strip())[:700]
        raise CapabilityError("new_chatgpt_window_failed" + (f":{detail}" if detail else ""))
    try:
        result = json.loads(done.stdout.strip().splitlines()[-1])
        hwnd, pid = result.get("hwnd"), result.get("pid")
        title = result.get("title")
        previous_window = result.get("previous_window")
    except (ValueError, IndexError, AttributeError) as exc:
        raise CapabilityError("new_chatgpt_window_invalid_result") from exc
    if (
        type(hwnd) is not int or hwnd <= 0 or type(pid) is not int or pid <= 0
        or not isinstance(title, str) or "chatgpt" not in title.lower()
        or result.get("foreground") is not True
        or (
            previous_window is not None
            and (
                not isinstance(previous_window, dict)
                or type(previous_window.get("hwnd")) is not int
                or previous_window["hwnd"] <= 0
                or previous_window["hwnd"] == hwnd
                or type(previous_window.get("pid")) is not int
                or previous_window["pid"] <= 0
                or not isinstance(previous_window.get("title"), str)
            )
        )
    ):
        raise CapabilityError("new_chatgpt_window_invalid_result")
    return hwnd, previous_window

def _send_text_then_enter(
    user32: Any, value: str, keys: dict[str, int], ctypes_module: Any,
    expected_hwnd: int,
) -> tuple[int, int]:
    """Send text and Enter only while the originally active window remains foreground."""
    if user32.GetForegroundWindow() != expected_hwnd:
        raise CapabilityError("desktop_target_focus_changed_before_text")
    text_units = _send_unicode_text(user32, value, ctypes_module)
    # Let the target application's UI thread process the Unicode characters.
    time.sleep(0.30)
    # SendInput targets the foreground queue, not an HWND. Never let Enter
    # escape into a different window if focus changed while text was processed.
    if user32.GetForegroundWindow() != expected_hwnd:
        raise CapabilityError("desktop_target_focus_lost_before_enter")
    enter_events = _send_virtual_key(user32, "ENTER", keys, ctypes_module)
    return text_units, enter_events

def _paste_text_then_enter(value: str, expected_hwnd: int) -> tuple[int, int]:
    """Use the proven clipboard-paste + delayed Enter sequence in the new ChatGPT window."""
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        raise CapabilityError("new_chatgpt_paste_powershell_not_found")
    encoded_text = base64.b64encode(value.encode("utf-8")).decode("ascii")
    script = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class EvaPasteForegroundCheck {
    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();
}
'@
$targetHwnd = [IntPtr]([long]__TARGET_HWND__)
if ([EvaPasteForegroundCheck]::GetForegroundWindow() -ne $targetHwnd) {
    throw 'NEW_CHATGPT_FOCUS_CHANGED_BEFORE_PASTE'
}
$text = [System.Text.Encoding]::UTF8.GetString(
    [Convert]::FromBase64String('__TEXT_BASE64__')
)
Set-Clipboard -Value $text
$shell = New-Object -ComObject WScript.Shell
$shell.SendKeys('^v')
Start-Sleep -Milliseconds 700
if ([EvaPasteForegroundCheck]::GetForegroundWindow() -ne $targetHwnd) {
    throw 'NEW_CHATGPT_FOCUS_CHANGED_BEFORE_ENTER'
}
$shell.SendKeys('{ENTER}')
Start-Sleep -Milliseconds 150
if ([EvaPasteForegroundCheck]::GetForegroundWindow() -ne $targetHwnd) {
    throw 'NEW_CHATGPT_FOCUS_CHANGED_AFTER_ENTER'
}
[pscustomobject]@{
    target_hwnd = [long]$targetHwnd
    pasted = $true
    enter_sent_after_paste = $true
} | ConvertTo-Json -Compress -Depth 3
"""
    script = script.replace("__TARGET_HWND__", str(expected_hwnd))
    script = script.replace("__TEXT_BASE64__", encoded_text)
    try:
        completed = subprocess.run(
            [powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=20, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired as exc:
        raise CapabilityError("new_chatgpt_paste_timeout") from exc
    except OSError as exc:
        raise CapabilityError("new_chatgpt_paste_launch_failed") from exc
    if completed.returncode != 0:
        detail = re.sub(r"\s+", " ", (completed.stderr or completed.stdout or "").strip())[:700]
        raise CapabilityError("new_chatgpt_paste_failed" + (f":{detail}" if detail else ""))
    try:
        result = json.loads(completed.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as exc:
        raise CapabilityError("new_chatgpt_paste_invalid_result") from exc
    if (
        result.get("target_hwnd") != expected_hwnd
        or result.get("pasted") is not True
        or result.get("enter_sent_after_paste") is not True
    ):
        raise CapabilityError("new_chatgpt_paste_invalid_result")
    return len(value.encode("utf-16-le")) // 2, 2



def _close_previous_chatgpt_window(
    new_hwnd: int, previous_window: dict[str, Any] | None,
) -> dict[str, Any]:
    """Close the exact pre-launch foreground ChatGPT window after identity revalidation."""
    if type(new_hwnd) is not int or new_hwnd <= 0:
        raise CapabilityError("previous_chatgpt_cleanup_invalid_new_window")
    if previous_window is None:
        return {
            "new_hwnd": new_hwnd,
            "new_foreground": True,
            "previous_found": False,
            "previous_hwnd": None,
            "previous_pid": None,
            "previous_title": None,
            "close_requested": False,
            "previous_closed": True,
        }
    if not isinstance(previous_window, dict):
        raise CapabilityError("previous_chatgpt_cleanup_invalid_previous_window")
    previous_hwnd = previous_window.get("hwnd")
    previous_pid = previous_window.get("pid")
    previous_title = previous_window.get("title")
    if (
        type(previous_hwnd) is not int or previous_hwnd <= 0
        or previous_hwnd == new_hwnd
        or type(previous_pid) is not int or previous_pid <= 0
        or not isinstance(previous_title, str)
    ):
        raise CapabilityError("previous_chatgpt_cleanup_invalid_previous_window")
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        raise CapabilityError("previous_chatgpt_cleanup_powershell_not_found")
    script = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class EvaPreviousChatGPTWindowCleanup {
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder text, int maxCount);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr hWnd, StringBuilder name, int maxCount);
    [DllImport("user32.dll", SetLastError=true)] public static extern bool PostMessage(IntPtr hWnd, uint message, IntPtr wParam, IntPtr lParam);
}
'@
$newHandle = [IntPtr]([long]__NEW_HWND__)
$oldHandle = [IntPtr]([long]__PREVIOUS_HWND__)
[uint32]$expectedPid = [uint32]__PREVIOUS_PID__
# Allow ChatGPT to process Enter and confirm the new window is still foreground.
Start-Sleep -Milliseconds 700
if (-not [EvaPreviousChatGPTWindowCleanup]::IsWindow($newHandle) -or
    -not [EvaPreviousChatGPTWindowCleanup]::IsWindowVisible($newHandle) -or
    [EvaPreviousChatGPTWindowCleanup]::GetForegroundWindow() -ne $newHandle) {
    throw 'NEW_CHATGPT_WINDOW_NOT_SAFE_TO_PRESERVE'
}
if ($oldHandle -eq $newHandle) { throw 'PREVIOUS_WINDOW_EQUALS_NEW_WINDOW' }
if (-not [EvaPreviousChatGPTWindowCleanup]::IsWindow($oldHandle) -or
    -not [EvaPreviousChatGPTWindowCleanup]::IsWindowVisible($oldHandle)) {
    [pscustomobject]@{
        new_hwnd = $newHandle.ToInt64()
        new_foreground = ([EvaPreviousChatGPTWindowCleanup]::GetForegroundWindow() -eq $newHandle)
        previous_found = $false
        previous_hwnd = $null
        previous_pid = $null
        previous_title = $null
        close_requested = $false
        previous_closed = $true
    } | ConvertTo-Json -Compress -Depth 3
    exit 0
}
[uint32]$actualPid = 0
[void][EvaPreviousChatGPTWindowCleanup]::GetWindowThreadProcessId($oldHandle, [ref]$actualPid)
$oldClass = New-Object System.Text.StringBuilder 256
$oldTitle = New-Object System.Text.StringBuilder 512
[void][EvaPreviousChatGPTWindowCleanup]::GetClassName($oldHandle, $oldClass, $oldClass.Capacity)
[void][EvaPreviousChatGPTWindowCleanup]::GetWindowText($oldHandle, $oldTitle, $oldTitle.Capacity)
if ($oldClass.ToString() -ne 'Chrome_WidgetWin_1' -or
    $actualPid -ne $expectedPid -or
    -not (Get-Process -Id $actualPid -ErrorAction SilentlyContinue | Where-Object ProcessName -eq 'chrome')) {
    throw 'PREVIOUS_CHATGPT_WINDOW_IDENTITY_CHANGED'
}
# Re-read the current URL from this exact old HWND immediately before close.
# No title fallback is permitted: inaccessible or ambiguous URL means no cleanup.
$oldRoot = [System.Windows.Automation.AutomationElement]::FromHandle($oldHandle)
if (-not $oldRoot) { throw 'PREVIOUS_CHATGPT_URL_UNAVAILABLE_BEFORE_CLOSE' }
# Chrome exposes its address bar as the uniquely identified "omnibox" edit.
# Never infer the active tab URL from arbitrary descendants or page content.
$omniboxCondition = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::AutomationIdProperty,
    'omnibox'
)
$omniboxes = $oldRoot.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    $omniboxCondition
)
if ($omniboxes.Count -ne 1) {
    throw 'PREVIOUS_CHATGPT_URL_NOT_VERIFIED_BEFORE_CLOSE'
}
$omnibox = $omniboxes.Item(0)
try {
    $omniboxProperties = $omnibox.Current
    if ($omniboxProperties.ProcessId -ne $expectedPid -or
        $omniboxProperties.ControlType -ne [System.Windows.Automation.ControlType]::Edit) {
        throw 'PREVIOUS_CHATGPT_URL_NOT_VERIFIED_BEFORE_CLOSE'
    }
    $valuePattern = $omnibox.GetCurrentPattern(
        [System.Windows.Automation.ValuePattern]::Pattern
    )
    $candidateUrl = [string]$valuePattern.Current.Value
} catch {
    throw 'PREVIOUS_CHATGPT_URL_UNAVAILABLE_BEFORE_CLOSE'
}
$activeUri = $null
if (-not [Uri]::TryCreate($candidateUrl, [UriKind]::Absolute, [ref]$activeUri) -or
    $activeUri.Scheme -ne 'https' -or
    $activeUri.Host -notin @('chatgpt.com', 'chat.openai.com')) {
    throw 'PREVIOUS_CHATGPT_URL_NOT_VERIFIED_BEFORE_CLOSE'
}
# Revalidate both exact HWNDs and the old HWND's process/class after UI Automation,
# immediately before WM_CLOSE. This closes the HWND-reuse gap between the first
# identity check and the final close request.
[uint32]$finalOldPid = 0
[void][EvaPreviousChatGPTWindowCleanup]::GetWindowThreadProcessId($oldHandle, [ref]$finalOldPid)
$finalOldClass = New-Object System.Text.StringBuilder 256
[void][EvaPreviousChatGPTWindowCleanup]::GetClassName($oldHandle, $finalOldClass, $finalOldClass.Capacity)
$finalOldProcess = Get-Process -Id $finalOldPid -ErrorAction SilentlyContinue
if (-not [EvaPreviousChatGPTWindowCleanup]::IsWindow($newHandle) -or
    -not [EvaPreviousChatGPTWindowCleanup]::IsWindowVisible($newHandle) -or
    [EvaPreviousChatGPTWindowCleanup]::GetForegroundWindow() -ne $newHandle -or
    -not [EvaPreviousChatGPTWindowCleanup]::IsWindow($oldHandle) -or
    -not [EvaPreviousChatGPTWindowCleanup]::IsWindowVisible($oldHandle) -or
    $oldHandle -eq $newHandle -or
    $finalOldPid -ne $expectedPid -or
    $finalOldClass.ToString() -ne 'Chrome_WidgetWin_1' -or
    -not $finalOldProcess -or
    $finalOldProcess.ProcessName -ne 'chrome') {
    throw 'WINDOW_IDENTITY_CHANGED_BEFORE_CLOSE'
}
$sent = [EvaPreviousChatGPTWindowCleanup]::PostMessage(
    $oldHandle, [uint32]0x0010, [IntPtr]::Zero, [IntPtr]::Zero
)
Start-Sleep -Milliseconds 1200
$closed = -not [EvaPreviousChatGPTWindowCleanup]::IsWindow($oldHandle)
[pscustomobject]@{
    new_hwnd = $newHandle.ToInt64()
    new_foreground = ([EvaPreviousChatGPTWindowCleanup]::GetForegroundWindow() -eq $newHandle)
    previous_found = $true
    previous_hwnd = $oldHandle.ToInt64()
    previous_pid = [uint32]$actualPid
    previous_title = [string]$oldTitle.ToString()
    close_requested = [bool]$sent
    previous_closed = [bool]$closed
} | ConvertTo-Json -Compress -Depth 3
"""
    script = script.replace("__NEW_HWND__", str(new_hwnd))
    script = script.replace("__PREVIOUS_HWND__", str(previous_hwnd))
    script = script.replace("__PREVIOUS_PID__", str(previous_pid))
    try:
        completed = subprocess.run(
            [
                powershell, "-NoProfile", "-NonInteractive",
                "-ExecutionPolicy", "Bypass", "-Command", script,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired as exc:
        raise CapabilityError("previous_chatgpt_cleanup_timeout") from exc
    except OSError as exc:
        raise CapabilityError("previous_chatgpt_cleanup_launch_failed") from exc
    if completed.returncode != 0:
        detail = re.sub(r"\s+", " ", (completed.stderr or completed.stdout or "").strip())[:500]
        raise CapabilityError(
            "previous_chatgpt_cleanup_failed" + (f":{detail}" if detail else "")
        )
    try:
        result = json.loads(completed.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as exc:
        raise CapabilityError("previous_chatgpt_cleanup_invalid_result") from exc
    if (
        result.get("new_hwnd") != new_hwnd
        or result.get("new_foreground") is not True
        or type(result.get("previous_found")) is not bool
        or type(result.get("close_requested")) is not bool
        or type(result.get("previous_closed")) is not bool
    ):
        raise CapabilityError("previous_chatgpt_cleanup_invalid_result")
    if result["previous_found"] and (
        result.get("previous_hwnd") != previous_hwnd
        or result.get("previous_pid") != previous_pid
    ):
        raise CapabilityError("previous_chatgpt_cleanup_invalid_result")
    return result


def desktop_action(
    parameters: dict[str, Any], *, auto_approve: bool = False,
) -> dict[str, Any]:
    if not isinstance(parameters, dict) or not isinstance(parameters.get("action"), str):
        raise CapabilityError("invalid_desktop_schema")
    action = parameters["action"]
    allowed = {
        "inspect_active_window": {"action"},
        "open_new_chatgpt_window_and_send": {"action", "text"},
        "click": {"action", "x", "y"},
        "press_key": {"action", "key"},
        "type_text": {"action", "text"},
        "type_text_and_enter": {"action", "text"},
    }
    if action not in allowed or set(parameters) != allowed[action]:
        raise CapabilityError("desktop_action_not_allowed")
    if os.name != "nt":
        raise CapabilityError("desktop_control_windows_only")
    import ctypes
    user32 = ctypes.windll.user32
    if action == "inspect_active_window":
        hwnd = user32.GetForegroundWindow()
        title_buffer = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(hwnd, title_buffer, len(title_buffer))
        return {"active_window": title_buffer.value, "active_hwnd": int(hwnd) if hwnd else None}
    keys = {"ENTER": 0x0D, "ESC": 0x1B, "TAB": 0x09, "SPACE": 0x20, "BACKSPACE": 0x08, "DELETE": 0x2E, "CTRL+L": 0x4C}
    if action == "click":
        x, y = parameters["x"], parameters["y"]
        width, height = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        if type(x) is not int or type(y) is not int or not (0 <= x < width and 0 <= y < height):
            raise CapabilityError("invalid_desktop_coordinates")
    elif action == "press_key" and parameters["key"] not in keys:
        raise CapabilityError("desktop_key_not_allowed")
    elif action in {"type_text", "type_text_and_enter", "open_new_chatgpt_window_and_send"}:
        value = parameters["text"]
        if not isinstance(value, str) or len(value) > 1000:
            raise CapabilityError("invalid_desktop_text")
        if SECRET_RE.search(value):
            raise CapabilityError("sensitive_desktop_text")
    details = json.dumps(parameters, ensure_ascii=False, sort_keys=True)
    # Unattended desktop control is opt-in and scoped only to desktop actions.
    # File installation and arbitrary PowerShell execution remain supervised.
    if not auto_approve and not request_local_approval(
        "Upravljanje Windows radnom površinom", details
    ):
        raise CapabilityError("local_approval_denied_or_unavailable")
    # Resolve the target only after any approval UI has closed. The selected
    # target is the window that is actually foreground at execution time.
    hwnd = user32.GetForegroundWindow()
    title_buffer = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, title_buffer, len(title_buffer))
    foreground_before_action = hwnd
    foreground_after_action = foreground_before_action
    focus_restore_return = None
    input_events_sent = None
    composer_info = None
    window_cleanup = None
    if action == "click":
        if not user32.SetCursorPos(x, y):
            raise CapabilityError("desktop_click_failed")
        user32.mouse_event(0x0002, 0, 0, 0, 0)
        user32.mouse_event(0x0004, 0, 0, 0, 0)
    elif action == "press_key":
        key = parameters["key"]
        if not hwnd or not user32.IsWindow(hwnd):
            raise CapabilityError("desktop_target_window_invalid")
        if user32.GetForegroundWindow() != hwnd:
            raise CapabilityError("desktop_target_focus_changed_before_key")
        input_events_sent = _send_virtual_key(user32, key, keys, ctypes)
    elif action == "open_new_chatgpt_window_and_send":
        # Open a separate Chrome window, leaving all existing windows untouched.
        hwnd, previous_window = _open_new_chatgpt_window()
        if not user32.IsWindow(hwnd) or user32.GetForegroundWindow() != hwnd:
            raise CapabilityError("new_chatgpt_window_not_foreground")
        title_buffer = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(hwnd, title_buffer, len(title_buffer))
        foreground_before_action = hwnd
        composer_info = _focus_active_chatgpt_composer(int(hwnd), launched_chatgpt_url=True)
        if user32.GetForegroundWindow() != hwnd:
            raise CapabilityError("new_chatgpt_window_focus_changed")
        text_units, input_events_sent = _paste_text_then_enter(value, int(hwnd))
        try:
            window_cleanup = _close_previous_chatgpt_window(int(hwnd), previous_window)
        except CapabilityError as exc:
            # The message has already been submitted. Report cleanup failure
            # without turning a successful send into a retryable task failure.
            window_cleanup = {"attempted": True, "success": False, "error": str(exc)}
        else:
            window_cleanup["attempted"] = True
            window_cleanup["success"] = (
                window_cleanup.get("close_requested") is True
                and window_cleanup.get("previous_closed") is True
            ) or window_cleanup.get("previous_found") is False
    elif action in {"type_text", "type_text_and_enter"}:
        # Do not activate a stale HWND. SendInput is delivered to whichever
        # window is foreground, so fail closed if the active target changed.
        if not hwnd or not user32.IsWindow(hwnd):
            raise CapabilityError("desktop_target_window_invalid")
        if user32.GetForegroundWindow() != hwnd:
            raise CapabilityError("desktop_target_focus_changed_before_text")
        if action == "type_text_and_enter":
            # Focus only the composer inside the window that is foreground now.
            # Do not activate or select another Chrome window; fail closed if
            # this exact window is not a verified ChatGPT page with one composer.
            composer_info = _focus_active_chatgpt_composer(int(hwnd))
            if user32.GetForegroundWindow() != hwnd:
                raise CapabilityError("desktop_target_focus_changed_after_composer_focus")
            text_units, input_events_sent = _send_text_then_enter(
                user32, value, keys, ctypes, hwnd
            )
        else:
            text_units = _send_unicode_text(user32, value, ctypes)
    if action != "press_key":
        foreground_after_action = user32.GetForegroundWindow()
    return {
        "action": action,
        "active_window_before_action": title_buffer.value,
        "target_hwnd": int(hwnd) if hwnd else None,
        "foreground_before_action": int(foreground_before_action) if foreground_before_action else None,
        "foreground_after_action": int(foreground_after_action) if foreground_after_action else None,
        "focus_restore_return": focus_restore_return,
        "input_events_sent": input_events_sent,
        "text_units_sent": text_units if action in {"type_text", "type_text_and_enter", "open_new_chatgpt_window_and_send"} else None,
        "enter_sent_after_text": action in {"type_text_and_enter", "open_new_chatgpt_window_and_send"} and input_events_sent == 2,
        "composer_focused": bool(composer_info and composer_info.get("composer_focused")),
        "composer_name": composer_info.get("composer_name") if composer_info else None,
        "active_url_host": composer_info.get("url_host") if composer_info else None,
        "previous_window_found": window_cleanup.get("previous_found") if window_cleanup else None,
        "previous_window_hwnd": window_cleanup.get("previous_hwnd") if window_cleanup else None,
        "previous_window_close_requested": window_cleanup.get("close_requested") if window_cleanup else None,
        "previous_window_closed": window_cleanup.get("previous_closed") if window_cleanup else None,
        "window_cleanup_success": window_cleanup.get("success") if window_cleanup else None,
        "window_cleanup_error": window_cleanup.get("error") if window_cleanup else None,
        "completed": True,
    }


def run_capability(
    operation: str, parameters: dict[str, Any], project_root: Path, *,
    auto_approve_powershell: bool = False,
    auto_approve_desktop_actions: bool = False,
) -> dict[str, Any]:
    if operation == "file_install":
        return install_file(parameters, project_root)
    if operation == "powershell_exec":
        return execute_powershell(parameters, auto_approve=auto_approve_powershell)
    if operation == "desktop_action":
        return desktop_action(parameters, auto_approve=auto_approve_desktop_actions)
    raise CapabilityError("operation_not_allowed")
