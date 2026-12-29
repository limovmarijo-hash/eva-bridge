# Project 4 — Spiral cycle 136: preserve primary collision when Windows CloseHandle returns FALSE

## Independent boundary
The Windows publication path preserves an active publication exception when directory-handle cleanup raises. The adjacent API outcome where CloseHandle returns FALSE (without raising) is distinct and should be covered explicitly.

## Regression contract
- Force NtSetInformationFile to return STATUS_OBJECT_NAME_COLLISION.
- Simulate CloseHandle returning FALSE and setting a nonzero thread-local last-error value.
- Require the original FileExistsError to remain the surfaced exception.
- Require the existing target bytes to remain unchanged, the temporary source to remain available for cleanup, publication state to remain false, and exactly one close attempt.
- Release the deliberately retained test-owned native handle in test cleanup; never retry the production close.

## Scope and protection
Windows-only test addition. No production code changes, no merge to main, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, live trading, or new dependencies. Draft only.

## Verification gate
Run exact-head portable-core Python 3.10–3.14 and Windows response-temp tests. The Windows job must execute this specific regression and retain the original FileExistsError. CI does not establish local Lenovo UI activation.
