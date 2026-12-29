# Project 4 — Spiral cycle 134: assert the Windows invalid-HANDLE error code

## Isolated boundary
Cycle 133 verifies that a closed native directory HANDLE fails `GetFileInformationByHandle` before the published target is opened. A false return alone can represent other API failures. This cycle tightens the regression by requiring Windows `ERROR_INVALID_HANDLE` (numeric code 6), read immediately after the failed probe.

## Regression contract
- Reuse the real Windows directory HANDLE publication path.
- Close the real HANDLE exactly once, then inject the existing wrapper exception.
- Probe the closed HANDLE before opening the published target.
- Require the API call to fail specifically with `ERROR_INVALID_HANDLE` (6).
- Preserve publication state, temporary cleanup, and byte-identical target contents.
- Windows-only test; no production code changes.

## Scope and protection
Test-only Spiral follow-up. No merge to `main`, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, or new dependencies. Draft only.

## Verification
Require exact-head Windows native-handle tests, portable-core Python 3.10–3.14, and PowerShell checks. Windows logs must explicitly show the error-code assertion executing. CI does not establish local Lenovo UI behavior.