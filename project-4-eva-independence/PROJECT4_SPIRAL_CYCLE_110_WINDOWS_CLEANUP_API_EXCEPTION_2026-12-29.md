# Project 4 — Spiral cycle 110: Windows cleanup API-setup exception safety

Date: 2026-12-29

## Starting evidence

Cycles 104–109 verify cleanup idempotency for native false-return paths, successful cleanup, publication collisions, and a pre-existing cleanup tombstone. The outer cleanup method also uses a finally block to close its descriptor if native API setup raises before the first handle operation. That exception path lacked a direct regression.

## Isolated regression

- Create and write a real Windows response temporary file.
- Force the first ctypes.WinDLL lookup during cleanup to raise an OSError before any native rename/disposition operation.
- Count the real descriptor close operation.
- Require the first cleanup call to propagate the setup exception and the second call to return false.
- Require exactly one descriptor close, a closed object, and byte-for-byte preservation of the original private file.

Test and documentation only; no production cleanup behavior changes.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell. Inspect the Windows log to confirm the new test actually executes and passes. Preserve cycle-105 through cycle-109 regressions. Any test failure must fail its job.

## Safety boundary

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.