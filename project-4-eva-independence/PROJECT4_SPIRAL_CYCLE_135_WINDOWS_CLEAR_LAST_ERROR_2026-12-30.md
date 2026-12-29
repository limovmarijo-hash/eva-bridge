# Project 4 — Spiral cycle 135: clear last-error state before Windows HANDLE probe

## Isolated boundary
Cycle 134 requires GetFileInformationByHandle on the already-closed directory HANDLE to fail with ERROR_INVALID_HANDLE (6). A stale thread-local last-error value could otherwise make the assertion pass without proving that this API call set the expected error.

## Regression contract
- Clear ctypes' thread-local last-error slot immediately before the invalid-HANDLE probe.
- Invoke GetFileInformationByHandle on the closed HANDLE before opening the published target.
- Require the call to fail and set ERROR_INVALID_HANDLE (6).
- Preserve exactly-one-close, publication-state, cleanup, and byte-identical target assertions.
- Windows-only test; no production code changes.

## Scope and protection
Test-only Spiral follow-up. No merge to main, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, or new dependencies. Draft only.

## Verification
Require exact-head Windows native-handle tests, portable-core Python 3.10–3.14, and PowerShell checks. Windows logs must show the cleared-error probe and assertion executing. CI does not establish local Lenovo UI behavior.
