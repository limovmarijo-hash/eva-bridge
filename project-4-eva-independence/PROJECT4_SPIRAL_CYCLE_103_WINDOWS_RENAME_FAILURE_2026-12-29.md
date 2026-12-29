# Project 4 — Spiral cycle 103: Windows cleanup rename failure

Date: 2026-12-29

## Starting evidence

Cycle 102 verified the post-rename disposition-failure state: the real handle-bound rename succeeds, forced disposition failure makes cleanup return false, the handle closes, and the original payload remains in one tombstone.

The preceding cleanup state — failure of the initial handle-bound rename itself — also needs an explicit regression. In that case the private pathname should remain the original name and the original bytes must remain intact.

## Isolated cycle-103 regression

Add a Windows-only test that:
- Creates and fsyncs a temporary response payload.
- Forces the initial `FileRenameInfoEx` cleanup operation to fail.
- Requires `cleanup()` to return false and close the handle.
- Requires the original private temporary pathname to remain present.
- Reopens the original path and verifies the exact payload bytes remain unchanged.
- Requires no tombstone or additional file to be created.

No production code, installer pin, activation, stable runtime, or main changes.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows. The Windows job must execute both cycle-102 disposition-failure and cycle-103 rename-failure tests, and must fail on any Python test error.

These tests validate two explicit mocked native failure states on the hosted Windows runner; they do not prove all native filesystem failure modes or replace local Lenovo verification.

## Safety boundary

Test and documentation only. Draft only; no merge to main, no local Lenovo deployment, no stable runtime changes, no secrets, paid services, new dependencies, or financial activity.
