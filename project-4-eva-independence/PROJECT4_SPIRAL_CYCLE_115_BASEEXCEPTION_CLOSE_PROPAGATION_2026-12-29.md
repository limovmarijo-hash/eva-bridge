# Project 4 — Spiral cycle 115: propagate BaseException on successful publication cleanup

Date: 2026-12-29

## Newly isolated exception boundary

Cycle 114 verifies that a normal `Exception` raised by the Windows directory-handle close is propagated after successful publication, while the published state and response bytes remain intact. The implementation deliberately catches `BaseException` so it can preserve an already-active publication error; the complementary branch must still re-raise a non-`Exception` base exception when publication itself succeeded.

## Isolated regression

- Add a Windows-only test that performs the real handle-bound publication.
- The close proxy calls the real `CloseHandle` successfully, then raises a direct `BaseException` rather than an `Exception` subclass.
- Require the close exception to propagate, `published` to remain true, the target bytes to remain exact, and the close call to occur once.
- Require the temporary private link to remain safely cleanable and cleanup to remove only that private link.
- No production code, installer pin, publication algorithm, activation, Bridge, scheduler, or stable runtime changes.

## Verification gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell. Inspect the Windows log to confirm the new test actually executes and passes, and preserve the cycle-105 through cycle-114 publication and cleanup regressions.

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
