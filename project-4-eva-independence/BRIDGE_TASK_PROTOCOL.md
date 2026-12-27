# EVA Local Bridge task protocol v1

The ChatGPT side submits one immutable JSON file to the private relay repository requests branch at tasks/<task_id>.json. The local bridge polls that branch and writes a result to the results branch at results/<task_id>.json.

## Request schema

All fields are required; additional fields are rejected.

\`\`\`json
{
  "schema_version": 1,
  "task_id": "32 lowercase hexadecimal characters",
  "created_at": "UTC ISO-8601 timestamp",
  "expires_at": "UTC ISO-8601 timestamp, no more than 24 hours after creation",
  "operation": "health_check",
  "parameters": {}
}
\`\`\`

Allowed operation values:
- health_check
- powershell_diagnostics
- ollama_list
- ollama_running
- run_project_tests
- compile_project

The parameters object must be empty. There is intentionally no remote command, script, path, prompt, file-content, or shell parameter.

## Result schema

Successful result:

\`\`\`json
{
  "schema_version": 1,
  "task_id": "same task ID",
  "operation": "health_check",
  "status": "success",
  "completed_at": "UTC ISO-8601 timestamp",
  "result": {
    "bridge_version": "0.1.0",
    "python_version": "3.x",
    "platform": "Windows",
    "project_available": true,
    "ollama_cli_available": true,
    "powershell_available": true,
    "duration_seconds": 0.1
  }
}
\`\`\`

Errors contain only a short error code, not raw process output or local paths.

## Submission checklist

1. Confirm the repository is private and the ChatGPT GitHub connection has access.
2. Generate a fresh random 32-character lowercase hexadecimal task ID.
3. Set created_at to current UTC and expires_at to no more than 24 hours later.
4. Create tasks/<task_id>.json on branch requests.
5. Poll/read results/<task_id>.json on branch results.
6. Never submit secrets, private file contents, arbitrary command strings, or personal data.


## Protocol v2 — supervised capabilities

Version 1 remains valid for the original six fixed operations and requires empty parameters. Version 2 is required for the new capability operations. The task JSON limit is 3,000,000 UTF-8 bytes; IDs and expiry rules remain unchanged.

Version 2 operations:

- \`file_install\`: exact parameters \`relative_path\`, \`content_base64\`, \`sha256\`. UTF-8 text only, maximum 128 KiB. Destination must remain inside the configured Project 4 root. Absolute paths, traversal, symlinks, credential/database files, and protected directories are rejected. Existing files are backed up before atomic replacement.
- \`powershell_exec\`: exact parameters \`script_base64\`, \`sha256\`, \`timeout_seconds\`. UTF-8 PowerShell script maximum 32 KiB; timeout 1–600 seconds. The complete script and hash are shown in a local approval dialog before execution.
- \`desktop_action\`: supported shapes are \`{"action":"inspect_active_window"}\`, \`{"action":"click","x":100,"y":100}\`, \`{"action":"press_key","key":"ENTER"}\`, and \`{"action":"type_text","text":"..."}\`. Only the listed key names are accepted. Mutating actions require local approval.

All file writes, PowerShell scripts, and desktop mutations fail closed if the local interactive approval dialog is unavailable, times out, or is denied. This confirmation is separate from ChatGPT-side authorization.

PowerShell executes as the logged-in Bridge user without requesting elevation by default. It is arbitrary code execution with that user's existing permissions, not a sandbox. A script can access resources available to that user and may attempt to launch other processes. The dialog displays the complete script, but it must be reviewed carefully. Output is bounded and common secret patterns are redacted; redaction is not guaranteed.

Desktop control currently supports active-window title inspection, mouse click, a small key allowlist, and Unicode text entry. It does not capture or upload screenshots.

The file installer can modify files only within the configured Project 4 directory. It does not update \`%LOCALAPPDATA%\\EVA\\LocalBridge\`, replace the installed Bridge agent, change scheduled tasks, or modify other EVA automation. A separate staged upgrade path is required for those changes.


## Isolated staging relay queues

The v0.4.0 agent accepts optional request_branch and result_branch settings in its local config. Defaults remain requests and results for backward compatibility. The staging installer configures requests-v2 and results-v2; the stable v0.3.0 agent never polls those branches. Create version-2 tasks only on requests-v2 and read their matching results from results-v2.


### ChatGPT window lifecycle for the new-window desktop action

For desktop_action with action=open_new_chatgpt_window_and_send, the bridge opens and verifies a new ChatGPT Chrome window, focuses its composer, pastes the requested text, and sends Enter. Only after the Enter submission step succeeds does it inspect other visible top-level Chrome windows. Before launching, it records the exact foreground Chrome HWND and verifies its ChatGPT identity while that window is still foreground: first by searching UI Automation ValuePattern URLs for chatgpt.com or chat.openai.com, then by a guarded Chrome-title fallback containing ChatGPT. If neither check succeeds, it aborts before opening a new window. After Enter succeeds, it considers only that captured HWND, revalidates the Chrome window class and process ID, then sends graceful WM_CLOSE. It does not depend on the old window title containing the word ChatGPT. The new target HWND is explicitly excluded and revalidated as foreground before cleanup. It never terminates Chrome processes or closes unrelated windows.

The result includes previous_window_found, previous_window_hwnd, previous_window_close_requested, previous_window_closed, and window_cleanup_success. If cleanup fails after Enter, the bridge still records the successful send and reports the cleanup error separately; it must not retry the message merely because the old window did not close. A previous_window_found=false result means there was no older ChatGPT window to retire.
