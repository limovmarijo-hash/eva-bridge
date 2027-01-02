# Slobodna Eva — Spiral cycle 422: align thread identity with the current operating phase

## Trigger and verified baseline

Cycle 421 completed its exact-head pull-request workflow and push workflow successfully on commit `1348ba21c87a447e7e5baf6baba14dbe0ff8ca5c`: six of six jobs passed in each run, including Windows and Python 3.10–3.14. The cycle-421 regression adds no production-code changes.

A fresh static audit of the cycle-421 branch found an important scope mismatch between the hardened event/receipt path and the current operating phase of Slobodna Eva.

## Current phase acceptance contract

The active Project 4 operating requirement is:

1. Every ten minutes, reactivate the same already-open ChatGPT conversation.
2. After activation, ChatGPT independently takes initiative on the projects and uses the Local Bridge when a local action is necessary.
3. EVA does not send reports, completion events, or response payloads in this phase.
4. Preserve the existing stable Windows activation, scheduler, Bridge, Chrome session, databases and local model. Experiments remain isolated in staging.
5. Do not create a new ChatGPT conversation/window, log out, change accounts, or disturb unrelated browser windows as a substitute for same-conversation reactivation.

## Fresh static findings

1. `gpt_activation_consumer.py` is an event/receipt consumer. Its current recovery path is concerned with safely restoring Git stashes after a receipt-publish failure. Cycles 418–421 harden that recovery path; they do not prove same-conversation reactivation.
2. `staging_thread_continuation.py` only queues a Bridge v2 `desktop_action` task on configured staging branches. Its module documentation explicitly says it does not poll, interact with the desktop, or establish that ChatGPT received a message.
3. `thread_continuation_adapter.py` derives `expected_thread_id` from local confirmed state and has no new-window fallback. However, that state is deliberately not wired into the stable ten-minute activation.
4. `thread_identity_state.py` currently requires a validated `response_received` receipt before it can persist a thread ID. That provenance dependency is incompatible with the current phase's explicit rule that EVA must not send completion events or response payloads. Reusing this module unchanged would silently reintroduce the superseded receipt workflow.
5. `Update-EVA-Local-Bridge-Staging-NewChatGPTWindow.ps1` is an isolated staging installer for a new-window flow. It is not the required same-conversation solution and must not be run for this objective.
6. `README.md` still describes same-thread reactivation as unverified and not wired into the stable ten-minute activation. The repository therefore does not establish that the current phase's core acceptance criterion has been achieved.

These are repository/static findings only. No local Lenovo UIA tree, current Chrome window, conversation URL, scheduler state, Bridge process, or foreground composer was inspected in this cycle. No claim is made that the live same-conversation activation currently works.

## Spiral decision

**Do not spend the next cycle extending the receipt/stash workflow unless a concrete safety defect requires it. Re-center Project 4 on the current same-conversation activation requirement.**

The next admissible implementation unit is a read-only, staging-only identity probe. It must:

- inspect only the already-open foreground Chrome/ChatGPT UI and its UI Automation/document hierarchy;
- record non-sensitive provenance sufficient to bind the top-level HWND, owning process, browser tab/document and composer to one conversation;
- accept a conversation identifier only when independently corroborated by the document/UIA context; a title, guessed URL, stale saved ID, or URL string alone is insufficient;
- prove that the composer is a descendant/control belonging to that same identified conversation;
- avoid typing, pressing Enter, navigating, opening/closing windows, changing focus beyond what read-only inspection inherently requires, or changing the stable scheduled task;
- avoid storing message text, private conversation content, cookies, tokens, or other secrets;
- report identity as unverified when any provenance link is missing or ambiguous.

Only after the read-only probe independently establishes the exact existing conversation and its composer should a separate staging send test be considered. That test must distinguish text insertion, Enter delivery, message acceptance, and assistant response as separate observable states. It must use the existing conversation, send no EVA report/receipt, and never fall back to a new window.

## Scope and preservation

- Documentation-only audit; no production code or local runtime changes.
- No local Bridge, scheduler, Chrome/UIA, SQLite, Ollama or installed-file changes.
- No new windows, messages, credentials, paid services, dependencies or subscriptions.
- No Project 2 changes, market capture, holdout access or live trading.
- No merge to `main`; this remains a draft stacked on Project 4 Spiral cycle 421 (#872).

## Evidence references

- Cycle 421 exact-head PR workflow: https://github.com/limovmarijo-hash/eva-bridge/actions/runs/53249784362
- Cycle 421 exact-head push workflow: https://github.com/limovmarijo-hash/eva-bridge/actions/runs/53249784387
- Current implementation files reviewed: `gpt_activation_consumer.py`, `staging_thread_continuation.py`, `thread_continuation_adapter.py`, `thread_identity_state.py`, `Update-EVA-Local-Bridge-Staging-NewChatGPTWindow.ps1`, and `README.md`.
