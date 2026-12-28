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

## Verified v2 desktop-action contract — 2026-12-28

The implementation's exact allowlist is authoritative. In addition to the basic shapes above, version-2 `desktop_action` accepts these two shapes:

- `{"action":"open_new_chatgpt_window_and_send","text":"..."}`
- `{"action":"type_text_and_enter","text":"..."}`
- `{"action":"continue_existing_chatgpt_thread_and_send","text":"...","expected_thread_id":"..."}`

For the existing-thread action, `expected_thread_id` must match the Bridge's 16–80 character thread-ID format. The capability checks the foreground ChatGPT window and its URL/thread identity before sending; a mismatch fails closed. The expected ID must come from independently confirmed thread state, not from the active window or caller-supplied guess. The text limit is 1,000 characters and sensitive-looking text is rejected.

The complete supported `desktop_action` shape set is therefore:

- `{"action":"inspect_active_window"}`
- `{"action":"open_new_chatgpt_window_and_send","text":"..."}`
- `{"action":"click","x":100,"y":100}`
- `{"action":"press_key","key":"ENTER"}`
- `{"action":"type_text","text":"..."}`
- `{"action":"type_text_and_enter","text":"..."}`
- `{"action":"continue_existing_chatgpt_thread_and_send","text":"...","expected_thread_id":"..."}`

The Bridge validates the exact key set for each action; extra or missing parameters are rejected. Desktop mutations use local approval unless the local configuration explicitly enables the separate desktop-action auto-approval option. ChatGPT-side authorization does not replace local approval.

## Result contract — implementation verified

For a successful task, the Bridge writes `results/<task_id>.json` on the configured result branch with exactly these top-level fields:

- `schema_version` (integer 1)
- `task_id` (same 32-character ID as the request)
- `operation` (same operation as the accepted request)
- `status` (`success`)
- `completed_at` (UTC timestamp)
- `result` (operation-specific object)

For a rejected or failed task, the Bridge writes the same path with `schema_version`, `task_id`, `operation` (`rejected_or_failed`), `status` (`error`), `completed_at`, and `error_code`. A reader must not treat a queued request, a missing result, or `status=error` as successful execution.

## Staging queue separation

The Bridge's configured `request_branch` and `result_branch` are independent settings. Stable defaults remain `requests` and `results`; the staging installation uses `requests-v2` and `results-v2`. A staging writer/reader must use the exact configured names and must not switch, fetch, publish to, or otherwise mutate the stable queues as a side effect.

The ActivationConsumer is a different component: it reads development handoff events from its configured result branch and publishes GPT response receipts there. It does not create Bridge task files under `tasks/` on the request branch and does not consume Bridge task results under `results/`. Do not infer Bridge task submission or completion from an ActivationConsumer receipt.

A future staging-only writer/reader must be independently tested for immutable task creation, task-ID correlation, exact result schema, duplicate submissions, conflicting existing task/result files, expiry, timeout, malformed JSON, and error results. It must report `queued` separately from Bridge-confirmed completion. No consumer wiring or stable activation change is authorized by this protocol note.

