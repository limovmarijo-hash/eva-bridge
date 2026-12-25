# EVA Local Bridge — security and setup

## Purpose

This is an outbound-only bridge between ChatGPT and the user's Lenovo. The local process polls a **private GitHub repository** over HTTPS/Git and returns structured result records. It does not open an inbound port, expose the PC to the internet, or require a paid API.

## Privacy boundary

- The relay repository must be **private**. Task and result records are visible to everyone with access to that private repository; private GitHub storage is not end-to-end encryption.
- Never put passwords, API keys, access tokens, private documents, or personal data into task JSON.
- ChatGPT's connected GitHub app must have access to the private relay repository.
- The existing Bridge runs as the current user with a limited scheduled-task principal, not as an administrator.

## Operations

The default configuration supports:
- health_check
- fixed powershell_diagnostics
- ollama_list and ollama_running
- run_project_tests (aggregate result only)
- compile_project (temporary bytecode outside the project)

The optional `powershell_exec` operation accepts one PowerShell script, but is **disabled by default**. It is enabled only by running the separate `Install-EVA-Remote-PowerShell.ps1` upgrade. That script backs up the installed Bridge and configuration, validates the candidate, preserves the existing task definition, and sets the local opt-in flag. Use `-RestartLocalBridge` only when ready to load the updated agent.

When enabled, arbitrary PowerShell runs as the logged-in standard user, with a 16 KiB script limit, 120-second timeout, and 12,000-character output cap. The temporary script is removed after execution. These are resource limits, not a security sandbox.

**Arbitrary PowerShell is powerful.** It can access, modify, or delete files and data available to the user account, start programs, and communicate over the network. Only submit commands you intend to authorize. Never use it to retrieve credentials, tokens, private documents, or other secrets. Do not use it for administrator actions, security-control changes, or modifications to the existing EVA Windows activation automation.

## Installation and opt-in

From the reviewed source directory, run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\Install-EVA-Remote-PowerShell.ps1 -RestartLocalBridge
```

Omit `-RestartLocalBridge` to install the files/configuration without restarting the current Bridge process. The script does not change the scheduled task's action, trigger, schedule, principal, or other settings.

## Operation

- The local Bridge polls the private relay; no inbound port is opened.
- Configuration is local at `%LOCALAPPDATA%\EVA\LocalBridge\bridge-config.json`.
- Logs are local at `%LOCALAPPDATA%\EVA\LocalBridge\logs\bridge.log`.
- The relay clone is local at `%LOCALAPPDATA%\EVA\LocalBridge\relay`.

The service requires Windows to be awake, signed in, and connected to the internet. This is discrete task execution, not continuous thought.
