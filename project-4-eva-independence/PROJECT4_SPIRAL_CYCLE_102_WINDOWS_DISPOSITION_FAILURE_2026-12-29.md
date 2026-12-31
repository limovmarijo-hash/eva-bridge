# Project 4 — Spiral cycle 102: Windows cleanup disposition failure

Date: 2026-12-29

## Starting evidence

Cycle 101 passed exact-head CI after correcting two findings:
- The production Windows no-replace collision test now verifies source bytes through the already-open handle rather than assuming a second path-based open is permitted.
- The Windows PowerShell workflow now exits immediately when any Python test command returns nonzero, preventing later successful commands from masking an earlier test failure.

Cycle 100's production helper removes its private Windows link by renaming the still-open file handle to a unique tombstone and then applying `FileDispositionInfoEx`. The normal path and replaced-private-name path are covered, but the post-rename disposition-failure state was not directly exercised.

## Isolated cycle-102 regression

Add a Windows-only test that:
- Creates and fsyncs a temporary response payload.
- Allows the real handle-bound rename to a unique tombstone to succeed.
- Forces only the subsequent `FileDispositionInfoEx` call to fail.
- Requires `cleanup()` to return false and close the original handle.
- Requires the original private pathname to be absent.
- Requires exactly one tombstone to remain with the original payload intact.

This verifies the fail-closed post-rename state and ensures cleanup does not silently lose the payload or report successful deletion when disposition fails.

No production code, installer pin, activation, stable runtime, or main changes.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows. The Windows job must execute the new disposition-failure test and fail on any Python test error. Inspect the Windows log for the new test result and the expected suite totals.

A passing test proves only the simulated disposition-failure recovery state on the hosted Windows runner. It does not prove that all native filesystem failure modes are recoverable or replace local Lenovo verification.

## Safety boundary

Test and documentation only. Draft only; no merge to main, no local Lenovo deployment, no stable runtime changes, no secrets, paid services, new dependencies, or financial activity.
