# Slobodna Eva — Spiral cycle 271: reject non-standard JSON constants in local GPT responses

## Finding

Cycle 270 hardened remote activation receipts, while source review of the same consumer found two remaining local response-envelope reads: normal response verification and recovery after a launcher exits nonzero. Both rejected duplicate keys but still inherited Python's permissive acceptance of `NaN`, `Infinity`, and `-Infinity` in unused extension fields.

## Change

Reuse the existing strict JSON constant hook in both response-file readers. Invalid constants now follow the existing fail-closed paths: normal response verification becomes `submitted_attempted`, while invalid recovery data is not promoted to a verified response. Add synthetic regressions for all three constants in both paths.

## Scope and safety

Only the two local response-envelope JSON readers and focused consumer tests change. No activation flow, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, local runtime, permissions, credentials, paid services, or new dependencies are changed. Tests use synthetic responses and mocked PowerShell execution.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 270, not `main`. No merge to `main`.

## Verification

Exact-head GitHub Actions validation on Python 3.10–3.14 and Windows/PowerShell is required. Results will be recorded after completion.
