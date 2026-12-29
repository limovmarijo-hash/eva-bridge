# Project 4 — Spiral cycle 104: failed cleanup idempotency

Date: 2026-12-29

## Starting evidence

Cycle 102 verified that a successful handle-bound rename followed by a failed disposition leaves one intact tombstone and closes the handle. Cycle 103 verified that failure of the initial handle-bound rename preserves the original private pathname and payload and closes the handle.

A separate contract remained untested: callers may invoke cleanup again after a failed cleanup result, for example from defensive/finally paths. Once the first attempt closes the descriptor, a repeated call must not issue another native operation or change the preserved filesystem state.

## Isolated cycle-104 regressions

Add two Windows-only tests:

1. Force the initial FileRenameInfoEx operation to fail. Call cleanup twice. Require both calls to return false, exactly one native call (class 22), a closed handle, and the original private file and payload to remain as the only directory entry.
2. Allow the real handle-bound rename to succeed and force only FileDispositionInfoEx to fail. Call cleanup twice. Require both calls to return false, exactly one rename and one disposition call ([22, 21]), a closed handle, and exactly one unchanged tombstone containing the original payload.

These tests lock down idempotent failure behavior; they do not add a retry, path-based fallback, or production behavior change.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows. The Windows job must execute the cycle-102 disposition-failure, cycle-103 rename-failure, and both cycle-104 idempotency tests. Inspect the Windows log for each test name and require the job to fail on any test error.

## Safety boundary

Test and documentation only. Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
