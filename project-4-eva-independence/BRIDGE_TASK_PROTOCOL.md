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
