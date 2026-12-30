# Project 4 — Spiral cycle 141: read-only existing-session UIA provenance probe

## Objective

Implement the next safe step identified by cycle 140: collect independently observable foreground-window and Chrome UI Automation provenance before any staging interaction. This probe is inspection-only.

## Probe behavior

`Inspect-EvaExistingChatSession.ps1`:
- reads the foreground HWND and owning PID/process;
- binds UI Automation to that already-foreground window only;
- for Chrome, counts the `omnibox` AutomationId and reads its ValuePattern without printing the raw URL;
- classifies the route and emits a thread-ID candidate only for a structurally constrained HTTPS ChatGPT `/c/<id>` route;
- inventories a bounded number of Edit and Document controls using non-content properties only;
- emits no page text, composer text, response text, or raw URL.

The script does not call SetFocus, SendKeys, click, type, navigate, open/close windows, change tabs, launch a process, or modify any file. It does not submit a message and cannot establish that a composer is safe to use.

## Verification boundary

The Project 4 workflow parses this script under PowerShell 7 and Windows PowerShell 5.1. That proves syntax only. GitHub CI does not expose Marijo's live Lenovo foreground window or Chrome UIA tree. Actual HWND/PID, omnibox uniqueness, document identity and composer identity remain unverified until the script is run locally in the staging environment.

## Spiral decision

If the foreground process is not Chrome, the omnibox is missing/ambiguous, the URL is unreadable, or the route is not an existing conversation candidate, the output reports that state and no interaction follows. The thread ID is an observation candidate, not an independently trusted expected ID. Do not feed it back as `expected_thread_id` in the same attempt; independent provenance and state-store binding remain mandatory.

No changes to stable Lenovo activation, Task Scheduler, Bridge, Chrome session, SQLite, Ollama, model files or installed runtime. No merge to `main`, no paid services, secrets, or live trading. Draft/unmerged only.
