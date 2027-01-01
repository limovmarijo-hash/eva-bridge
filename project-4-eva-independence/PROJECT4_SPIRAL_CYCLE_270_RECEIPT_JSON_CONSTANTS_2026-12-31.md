# Slobodna Eva — Spiral cycle 270: reject non-standard JSON constants in remote activation receipts

## Finding

Cycle 269 hardened the local activation-state reader against the non-standard JSON tokens `NaN`, `Infinity`, and `-Infinity`. A separate persisted-input boundary remained: `ActivationConsumer._read_receipt()` parsed remote activation receipts with duplicate-key rejection but without the same `parse_constant` hook. Python's default JSON decoder therefore accepted non-standard numeric constants in otherwise valid receipt objects, including unused extension fields.

## Change

Reuse the existing `_reject_nonstandard_json_constant` hook in the remote receipt reader. Such inputs now follow the existing `activation_receipt_invalid` failure contract. Add focused regressions for extension-field NaN, positive Infinity, and negative Infinity while preserving acceptance of valid legacy and minimized receipts.

## Scope and safety

Only the remote persisted-receipt JSON parser and its focused tests change. No activation flow, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, local runtime, strategy, live trading, credentials, paid services, or new dependencies are changed. Tests use synthetic receipt data and mocked Git operations.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 269, not `main`. No merge to `main`.

## Verification

Exact-head GitHub Actions validation is required on Python 3.10–3.14 and Windows/PowerShell. Results will be recorded after the run completes.
