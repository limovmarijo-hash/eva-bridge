# Project 4 — local thread-identity state contract

Date: 2026-12-28  
Branch: `research/project4-thread-identity-state-2026-12-28`  
Scope: isolated persistence contract prototype following Spiral Cycle 11. No production integration.

## Why this exists

The existing-thread Bridge action requires an `expected_thread_id` that must come from an independent durable source. Cycle 11 found that the current launcher, development handoff and activation consumer do not yet persist that ID. Reading the active URL and then using that same value as the expected ID would defeat the independent comparison.

## Contract implemented here

- A record is accepted only when a response envelope has schema version 1, a valid correlation UUID, a non-empty bounded response body, and timezone-aware ordered submission/capture timestamps.
- The observed URL must be HTTPS on exactly `chatgpt.com` or `chat.openai.com`, use the default HTTPS port, contain no credentials/query/fragment, and have exactly the path `/c/{thread_id}`.
- The stored record contains the validated thread ID, allowed host, correlation ID, timestamps, SHA-256 of the response text, status `response_received`, and an explicit provenance label.
- The response body and full URL are not persisted.
- Writes use a same-directory temporary file, fsync, and atomic replace. Symlink state paths are rejected. Reads validate the complete schema and hash format.
- Invalid evidence is rejected before the existing state file is changed.

## Important limits

This module does **not** prove that an arbitrary caller really read the active Chrome omnibox. It validates the URL and the correlated response envelope it is given. The caller must independently obtain the URL from the correct foreground Chrome HWND's unique `AutomationId=omnibox` control, verify PID and `ControlType=Edit`, and only call this module after the correlated response capture has succeeded.

The current `Start-Eva-HandoffActivation.ps1` does not yet add an observed thread URL to its response envelope. The module is deliberately not wired into the production consumer or any scheduler in this change. No local Windows UIA behavior, permissions/ACLs, or Lenovo runtime compatibility is claimed.

## Verification gate

Run `python -m unittest -v test_thread_identity_state.py` and `python -m py_compile thread_identity_state.py test_thread_identity_state.py` in CI. A later, separate change may add PowerShell omnibox capture and consumer integration only after review. The protected ten-minute activation remains out of scope.
