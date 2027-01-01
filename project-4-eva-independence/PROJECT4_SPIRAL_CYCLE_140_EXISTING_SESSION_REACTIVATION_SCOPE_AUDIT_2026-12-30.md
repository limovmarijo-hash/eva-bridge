# Project 4 — Spiral cycle 140: existing-session reactivation scope audit

## Why this cycle exists

The current operating requirement for Slobodna Eva is narrower than the reciprocal event/response workflow described in the older handoff design:

- Every 10 minutes, reactivate the same existing ChatGPT conversation.
- After activation, ChatGPT takes initiative on the projects and uses the Local Bridge when a local action is necessary.
- EVA does not send reports, completion events, or response payloads in this phase.
- Preserve the existing stable Windows activation, scheduled task, Bridge, Chrome session, database, and model. All experiments remain isolated in staging.
- Do not create a new ChatGPT conversation/window as a substitute for reactivating the known conversation.

## Independent static findings

Reviewed the Project 4 code and design documentation at the Spiral cycle-139 branch head.

1. `RECIPROCAL_DEVELOPMENT_LOOP.md` describes a completion-event consumer that opens a **new ChatGPT window**, submits a task-specific prompt, waits for a correlated response, and publishes a response receipt.
2. `gpt_activation_consumer.py` implements that event/response path. Its prompt also hard-codes the old branch `eva/local-bridge-2026-12-24` and PR `#7`, so it is stale relative to the current project branch/PR history.
3. `Start-Eva-HandoffActivation.ps1` is described by the reciprocal-loop document as a separate new-window launcher, not as a verified same-conversation reactivation mechanism.
4. The thread-identity state prototype in PR #46 is deliberately isolated and requires an independently sourced, correctly correlated thread ID. It is not integrated into the stable launcher, scheduler, Bridge, or Consumer.
5. The cycle-139 response-temp work is isolated storage/publication hardening. Its successful CI does not establish that the existing ChatGPT conversation can be safely targeted or reactivated.

These are repository/code findings only. No live Lenovo UI Automation, current Chrome window, conversation URL, or foreground composer was inspected in this cycle. No claim is made that the same-conversation activation path is operational.

## Corrected acceptance boundary

A future staging-only implementation must demonstrate all of the following before any stable integration:

- Identify the already-open ChatGPT conversation using independent, read-only evidence from the actual foreground Chrome UIA/document context; do not infer identity from a stale title, a guessed URL, or an unverified stored thread ID.
- Bind the activation attempt to the exact existing conversation and verify the composer belongs to that same conversation before typing.
- Reactivate that conversation without opening a new ChatGPT conversation/window, logging out, changing accounts, or disturbing unrelated browser windows.
- Submit only the short periodic reactivation instruction required for ChatGPT to resume initiative. Do not require an EVA completion event, EVA report, response receipt, or new-window handoff in this phase.
- Verify the submission in the existing conversation using observable UIA evidence; distinguish text insertion, Enter delivery, message acceptance, and assistant response as separate states. Never mark a send successful merely because text appeared in the composer.
- Preserve the existing stable two-hour/10-minute activation mechanism until a separately reviewed staging result proves the replacement or extension safe. No deployment from CI evidence alone.

## Spiral decision

This cycle makes no production-code or local-runtime change. The most useful next implementation step is a small, read-only staging probe that records only non-sensitive provenance: foreground HWND, owning process identity, Chrome top-level/document identity, current conversation identifier when actually exposed by the UIA tree, and the exact composer control identity. It must not type, send, close windows, or alter the stable scheduled task.

Only after that probe proves the correct existing conversation and composer should a separate staging send test be attempted. If UIA does not expose a trustworthy conversation identity, stop and improve the provenance method rather than guessing.

## Verification and exclusions

- Based on repository static inspection at Project 4 cycle-139 head `fd058672fd24f672736e31f263ed88c974d30046`.
- Cycle 139 exact-head CI remains separate evidence: four workflows / 24 jobs passed; the Windows response-temp suite ran 45 tests (13 skipped), including the post-publication process-control regression.
- This document-only cycle does not claim local UIA or end-to-end activation success.
- No changes to `main`, stable Lenovo runtime, Bridge, scheduler, SQLite database, Ollama model, Chrome session, or installed files.
- No merges, paid services, API subscriptions, credentials, secrets, live trading, or new dependencies.
- Draft/unmerged only.
