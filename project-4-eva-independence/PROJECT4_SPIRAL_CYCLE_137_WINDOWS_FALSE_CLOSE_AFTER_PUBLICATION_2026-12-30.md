# Project 4 — Spiral cycle 137: Windows CloseHandle FALSE after successful publication

## Independent boundary
Cycle 136 verifies that a FALSE return from CloseHandle must not mask an active publication collision. The complementary outcome is a successful publication followed by CloseHandle returning FALSE. The production path should surface the cleanup failure while retaining the already-published target and publication state.

## Isolated regression
- Simulate successful target publication with a real same-directory hard link.
- Simulate the directory CloseHandle API returning FALSE and setting a nonzero last-error value.
- Require the close failure to surface as OSError with the expected Windows error.
- Require exactly one production close attempt and temporary.published == True.
- Verify target bytes before and after explicit cleanup of the private temporary link.
- Release the deliberately retained test-owned directory handle exactly once outside the production path.

## Scope and protection
Windows-only test addition. No production code changes, no merge to main, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, live trading, or new dependencies. Draft only.

## Verification gate
Require exact-head Python 3.10–3.14 portable-core tests and Windows response-temp tests. The Windows job must execute this specific regression. Preserve the prior cycle-136 checks as separate evidence; do not infer local Lenovo UI activation from CI.
