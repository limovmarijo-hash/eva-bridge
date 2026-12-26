# GPT handoff consumer — Lenovo installation

This installer deploys the GPT handoff integration from the checked-out source tree. It is separate from the existing EVA activation task.

## What it installs

It backs up and replaces these Project 4 source files:
- autonomous_cli.py
- autonomous_loop.py
- development_handoff.py
- eva_local_bridge.py
- gpt_activation_consumer.py
- gpt_response_inbox.py

It also backs up and installs:
- %USERPROFILE%\EVA-Automation\Start-Eva-HandoffActivation.ps1
- %LOCALAPPDATA%\EVA\LocalBridge\eva_local_bridge.py

Backups are created under %LOCALAPPDATA%\EVA\InstallBackups\GPT-Handoff-<timestamp>\.

It creates a separate relay clone at %USERPROFILE%\.eva\gpt-activation-relay, plus a consumer configuration and runner script. An existing relay clone must have the expected private origin and a clean working tree. Its remote is never rewritten.

## What it does not change

- Existing EVA - ChatGPT automatic activation task, its trigger, action, or schedule.
- Existing EVA Local Bridge task definition or schedule.
- Existing databases, memory, Ollama models, credentials, or environment variables.
- GitHub relay repository configuration.

The Local Bridge program file is updated with a backup. Restarting its existing task is opt-in. The new GPT consumer scheduled task is opt-in and is never overwritten if it already exists.

## Preconditions

- Run from the repository root at the reviewed PR #7 commit.
- Git and Python must be available in PATH.
- The existing Project 4 directory and Local Bridge installation must exist.
- The private relay repository must already have requests-v2 and results-v2 branches.
- Git must already authenticate to the private relay.

## First installation — files only, no consumer task started

Open PowerShell in the checked-out repository root:

\`\`\`powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\Install-EVA-GPT-Activation-Consumer.ps1 -RestartLocalBridge
\`\`\`

Omit -RestartLocalBridge if you prefer to restart the existing Local Bridge task separately after inspecting the backup and installed files.

The installer does not create or start the GPT consumer task unless explicitly requested. It does not initiate a ChatGPT handoff during installation.

## Enable the separate consumer after the first supervised test

Only after checking that the relay has no stale pending handoff events and the files-only installation passed:

\`\`\`powershell
.\Install-EVA-GPT-Activation-Consumer.ps1 -RegisterScheduledTask -StartConsumer
\`\`\`

This creates a separate user-logon task named EVA - GPT Handoff Consumer and starts it. It does not modify the existing EVA activation task.

## Rollback

Stop and remove the new consumer task if it was created:

\`\`\`powershell
Stop-ScheduledTask -TaskName 'EVA - GPT Handoff Consumer' -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName 'EVA - GPT Handoff Consumer' -Confirm:$false -ErrorAction SilentlyContinue
\`\`\`

Restore the backed-up files from the timestamped backup directory to their original locations. The installer prints the exact backup path. Do not remove the relay clone or consumer state unless a deliberate reset is intended.

## Important limits

The consumer uses the already signed-in Chrome/ChatGPT session and Windows UI Automation. It does not use a paid API or store ChatGPT credentials. It is event-triggered, not continuous thought. A UI submission is not proof of a captured answer; only a correlated response envelope with a verified SHA-256 digest is accepted by the Local Bridge.
