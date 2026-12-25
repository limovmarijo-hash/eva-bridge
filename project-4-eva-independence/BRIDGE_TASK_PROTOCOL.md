# EVA Local Bridge task protocol v1

The ChatGPT side submits one immutable JSON file to the private relay repository requests branch at tasks/<task_id>.json. The local bridge polls that branch and writes a result to the results branch at results/<task_id>.json.

## Request schema

All fields are required; additional fields are rejected.

```json
{
  "schema_version": 1,
  "task_id": "32 lowercase hexadecimal characters",
  "created_at": "UTC ISO-8601 timestamp",
  "expires_at": "UTC ISO-8601 timestamp, no more than 24 hours after creation",
  "operation": "health_check",
  "parameters": {}
}
```

Allowed operation values:
- health_check
- powershell_diagnostics
- ollama_list
- ollama_running
- run_project_tests
- compile_project
- powershell_exec

For every operation except `powershell_exec`, `parameters` must be empty. For `powershell_exec`, it must contain exactly one field, `script`, with a non-empty UTF-8 PowerShell script no larger than 16 KiB. No additional parameters are accepted.

## Remote PowerShell execution

This capability is **disabled by default** and requires an explicit local opt-in. The opt-in upgrade script is `Install-EVA-Remote-PowerShell.ps1`; it backs up the current agent and config, sets `allow_remote_powershell=true`, validates Python syntax, and leaves the existing scheduled-task definition unchanged. Restarting the existing Bridge task is a separate switch.

When enabled:
- Scripts run as the existing limited user; the Bridge does not request elevation or create an administrator task.
- PowerShell runs with `-NoProfile -NonInteractive -ExecutionPolicy Bypass -File`.
- Maximum script size: 16 KiB.
- Maximum execution time: 120 seconds.
- Combined stdout/stderr returned to the relay is capped at 12,000 characters and marked when truncated.
- The temporary script file is removed after execution.
- Exit code and bounded output are returned. Non-zero exit codes are reported, not treated as transport failures.

**Important trust boundary:** this is genuine arbitrary PowerShell within the permissions of the logged-in user, not a sandbox. A script can read or modify anything that user can access, delete user files, start processes, or use the network. The output is stored in the private relay and is visible to users with access to that repository. Do not send secrets, credentials, private documents, or scripts that disclose them. Do not use this feature for administrator changes, security controls, or changes to the existing Windows activation automation.

## Result schema

Successful result:

```json
{
  "schema_version": 1,
  "task_id": "same task ID",
  "operation": "powershell_exec",
  "status": "success",
  "completed_at": "UTC ISO-8601 timestamp",
  "result": {
    "exit_code": 0,
    "output": "bounded PowerShell output",
    "timed_out": false,
    "duration_seconds": 0.1
  }
}
```

Errors contain only a short error code, not raw process output or local paths.

## Submission checklist

1. Confirm the repository is private and the ChatGPT GitHub connection has access.
2. Generate a fresh random 32-character lowercase hexadecimal task ID.
3. Set created_at to current UTC and expires_at to no more than 24 hours later.
4. Create tasks/<task_id>.json on branch requests.
5. Poll/read results/<task_id>.json on branch results.
6. Never submit secrets, private file contents, or personal data.
