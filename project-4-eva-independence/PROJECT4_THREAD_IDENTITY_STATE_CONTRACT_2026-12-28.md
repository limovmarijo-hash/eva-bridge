# Project 4 — local thread-identity state contract

Date: 2026-12-28  
Branch: `research/project4-thread-identity-state-2026-12-28`  
Scope: isolated persistence contract prototype following Spiral Cycle 11. No production integration.

## Why this exists

The existing-thread Bridge action requires an `expected_thread_id` that must come from an independent durable source. Cycle 11 found that the current launcher, development handoff and activation consumer do not yet persist that ID. Reading the active URL and then using that same value as the expected ID would defeat the independent comparison.

## Contract implemented here

- A record is accepted only when a response envelope has schema version 1, a valid correlation UUID, a non-empty bounded response body, and timezone-aware ordered submission/capture timestamps.
- The caller must also supply the expected correlation ID from the initiating activation event; the module validates an exact match with the response envelope. UUID syntax alone is not proof of correlation.
- The observed URL must be HTTPS on exactly `chatgpt.com` or `chat.openai.com`, use the default HTTPS port, contain no credentials/query/fragment, and have exactly the path `/c/{thread_id}`.
- The stored record contains the validated thread ID, allowed host, correlation ID, timestamps, SHA-256 of the response text, status `response_received`, and an explicit provenance label.
- The response body and full URL are not persisted.
- Writes use a same-directory temporary file, fsync, and atomic replace. Symlinks in the state path or any existing parent component are rejected.
- Reads validate the complete schema and hash format. An invalid existing state fails closed rather than being overwritten.
- Older response captures cannot replace newer thread state. Replaying the same correlated response is idempotent; competing records with equal capture timestamps are rejected.
- Regression tests cover malformed evidence, URL ambiguity, timestamp order, tampering, symlink paths, stale writes and idempotent replay.

## Important limits

This module does **not** prove that an arbitrary caller really read the active Chrome omnibox or independently obtained the expected correlation ID. The caller must load that ID from the initiating activation event, not copy it from the response envelope. The module validates the supplied ID against the envelope and validates the URL it is given. The caller must independently obtain the URL from the correct foreground Chrome HWND's unique `AutomationId=omnibox` control, verify PID and `ControlType=Edit`, and only call this module after the correlated response capture has succeeded.

The current `Start-Eva-HandoffActivation.ps1` does not yet add an observed thread URL to its response envelope. The module is deliberately not wired into the production consumer or any scheduler in this change. No local Windows UIA behavior, permissions/ACLs, or Lenovo runtime compatibility is claimed.

## Verification

GitHub Actions run `52228828809` completed successfully:
- Python unit-test matrix: 3.10, 3.11, 3.12, 3.13 and 3.14 — PASS.
- Project 4 `py_compile` check — PASS on all five versions.
- PowerShell syntax checks — PASS, including Windows PowerShell 5.1.

The protected ten-minute activation remains out of scope. Do not merge or install until a separate reviewed change supplies the independent omnibox capture and supervised Windows runtime verification.
