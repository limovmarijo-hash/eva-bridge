# Project 4 — Spiral cycle 111: cleanup close-error idempotency

Date: 2026-12-29

## Newly isolated lifecycle boundary

Cycle 110 verifies that a Windows native API setup exception still closes the descriptor exactly once. A separate failure boundary remains: the descriptor close operation itself can raise after the operating system has already closed the descriptor.

The previous cleanup ordering marked the object closed only after os.close returned. If close raised after releasing the descriptor, a second cleanup call could attempt to close the same numeric descriptor again. That is unsafe because the descriptor number may have been reused.

## Isolated correction and regression

- Mark the temporary object closed before invoking os.close in the cleanup finally block.
- Preserve propagation of the original close exception.
- Simulate a close wrapper that performs the real close and then raises OSError.
- Require the first cleanup call to propagate the error, the object to be marked closed, and the second cleanup call to return false without a second close.
- Count and assert exactly one close attempt.

This is a narrow lifecycle-state correction; no path cleanup, publication, inbox, activation, scheduler, Bridge, or stable runtime behavior is changed.

## Verification gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell. Confirm the new regression executes and passes on the matrix and Windows. Preserve all cycle-105 through cycle-110 cleanup regressions.

Draft only. No merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.

Implementation note: the staging installer source-blob integrity pin was refreshed to the exact Git blob SHA of the updated response_temp_file.py; the stable installer and deployed Lenovo runtime remain untouched.
