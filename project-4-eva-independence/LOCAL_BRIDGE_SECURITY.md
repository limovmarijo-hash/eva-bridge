# EVA Local Bridge — security and setup

## Purpose

This is an outbound-only bridge between ChatGPT and the user's Lenovo. The local process polls a **private GitHub repository** over HTTPS/Git and returns small, structured result records. It does not open an inbound port, expose the PC to the internet, or require a paid API.

The bridge is deliberately not a general remote shell.

## Privacy boundary

- The relay repository must be **private**. The installer refuses a public repository.
- The task queue and result records are visible to people who have access to that private repository.
- Results contain only allowlisted diagnostic fields and aggregate test summaries. Raw terminal output, file contents, environment variables, usernames, serial numbers, tokens, and local absolute paths are not uploaded. The test operation executes the already-installed local Project 4 test suite; only use it when that local code is trusted.
- Never put passwords, API keys, access tokens, private documents, or personal data into task JSON.
- ChatGPT's connected GitHub app must be granted access to this private relay repository before it can enqueue tasks or read results. This is a one-time account-side step and cannot be performed by the local installer.

## Allowed operations in version 0.1

- \`health_check\`: Python/platform and local tool availability.
- \`powershell_diagnostics\`: fixed PowerShell query for Windows/PowerShell version, RAM and C: free space.
- \`ollama_list\`: installed Ollama model names.
- \`ollama_running\`: currently loaded Ollama model names.
- \`run_project_tests\`: the Project 4 \`unittest\` suite; only aggregate counts/status are returned.
- \`compile_project\`: Python syntax compilation of Project 4 source files.

Remote tasks must use schema version 1, a 32-character lowercase hexadecimal task ID, empty parameters, and a maximum 24-hour lifetime. Unsupported operations and parameters are rejected. There is no \`shell\`, \`command\`, \`script\`, file-read, file-write, delete, install, or administrator operation.

## Installation on the Lenovo

Run PowerShell in the Project 4 directory:

\`\`\`powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\Install-EVA-Local-Bridge.ps1 -ProjectRoot "$HOME\EVA-Automation\Project4-SlobodnaEva"
\`\`\`

Prerequisites:
- Python available as \`python.exe\`;
- Git for Windows;
- GitHub CLI (\`gh\`) installed and authenticated with \`gh auth login\`;
- permission to create a private GitHub repository.

The installer creates \`OWNER/eva-local-bridge\` as a private repository (or uses the supplied \`-RelayRepository OWNER/NAME\`), initializes \`requests\` and \`results\` branches, installs the agent under \`%LOCALAPPDATA%\\EVA\\LocalBridge\`, and registers a logon task running as the current user with limited privileges. It does not request administrator privileges or change existing EVA/Windows automation tasks.

After installation, grant the ChatGPT GitHub connection access to that private relay repository. Until that is done, this chat cannot submit tasks to or read results from the relay.

## Operation

- The local task runs at user logon and polls every 20 seconds.
- \`Start-EVA-Local-Bridge.ps1\` runs it in the foreground for diagnostics.
- \`Stop-EVA-Local-Bridge.ps1\` stops the scheduled task/process.
- Logs are local at \`%LOCALAPPDATA%\\EVA\\LocalBridge\\logs\\bridge.log\`.
- Configuration is local at \`%LOCALAPPDATA%\\EVA\\LocalBridge\\bridge-config.json\`.
- The relay clone is local at \`%LOCALAPPDATA%\\EVA\\LocalBridge\\relay\`.

## Trust model and limitations

A private repository is a transport queue, not an end-to-end encrypted secret store. Anyone with repository access can read task metadata and results. The bridge trusts commits on its private \`requests\` branch as authorized task submissions; protect repository access and enable two-factor authentication on GitHub.

Version 0.1 supports diagnostics and verification only. It cannot run arbitrary PowerShell, modify source files, install software, or operate the desktop. Those capabilities require separate narrow operations, explicit approvals, and additional tests.

The service requires Windows to be awake, signed in, and connected to the internet. It does not bypass ChatGPT plan/tool limitations or guarantee instant delivery. It is not a continuous-thinking agent; it executes discrete queued tasks.
