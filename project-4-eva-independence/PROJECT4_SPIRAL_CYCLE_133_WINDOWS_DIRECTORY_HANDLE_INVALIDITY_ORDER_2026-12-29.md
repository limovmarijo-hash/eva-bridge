# Project 4 — Spiral cycle 133: verify Windows directory HANDLE invalidity before reuse

## Finding
Cycle 132 closed the Linux directory descriptor and checked its invalidity before opening the published target. The analogous Windows regression already closed the native directory HANDLE and then read the target, but did not check whether the HANDLE was invalid before that read could reuse its numeric value.

## Isolated test
- Exercise the Windows publication path with a real directory HANDLE.
- Perform the real `CloseHandle` successfully, then inject a wrapper `RuntimeError`.
- Require exactly one close attempt and probe `GetFileInformationByHandle` on the closed HANDLE before opening the published target.
- Verify publication state and byte-identical target contents after the invalid-handle probe.
- Windows-only; no production code changes.

## Scope and protection
Test-only Spiral follow-up. No merge to `main`, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, or new dependencies. Draft only.

## Verification
Require exact-head Project 4 portable-core Python 3.10–3.14 and Windows/PowerShell CI. Windows logs must explicitly show the new test executing. CI does not establish local Lenovo UI behavior.
