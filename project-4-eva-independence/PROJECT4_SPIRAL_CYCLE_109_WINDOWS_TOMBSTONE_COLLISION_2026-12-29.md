# Project 4 — Spiral cycle 109: Windows cleanup tombstone collision

Date: 2026-12-29

## Starting evidence

Cycle 108 verifies idempotent Windows cleanup after publication is rejected because the final inbox target already exists. Earlier cycles cover mocked rename failure and disposition failure. A separate native boundary remains: the generated cleanup tombstone pathname itself may already exist.

## Isolated regression

- Create a real Windows response temporary file and preserve its payload.
- Pre-create the exact cleanup tombstone path with distinct sentinel bytes.
- Fix the UUID only for this test so the real handle-bound rename deterministically collides with that existing tombstone.
- Call cleanup twice and require both calls to return false.
- Require exactly one native rename (information class 22), no disposition call, a closed descriptor, and byte-for-byte preservation of both the original private file and the pre-existing tombstone.

Test and documentation only; no production cleanup behavior changes.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell. Inspect the Windows log to confirm the new test actually executes and passes. Preserve cycle-105 through cycle-108 regressions. Any test failure must fail its job.

## Safety boundary

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
