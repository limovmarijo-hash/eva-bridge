# Slobodna Eva — Spiral cycle 429: verify Edit inventory count contract

## Trigger

Cycle 428 separates the observed Edit-control count from the bounded 40-item retained list. Its source-contract tests already verify the count increment occurs before the retention guard and that the capacity/overflow predicate is present. A further narrow regression makes the lifecycle and serialized diagnostic contract explicit.

## Narrow regression

- Require exactly one per-probe initialization of `$editControlsDiscovered` to zero.
- Require exactly one discovery increment in the non-omnibox Edit branch, before the 40-control retention guard.
- Require exactly one serialization of the discovered count, retained count and retained list.
- Preserve the existing capacity and actual-truncation expressions.
- Preserve the hard-false `thread_identity_verified` and `send_authorized` fields.

This is test and documentation only. No production PowerShell behavior changes.

## Verification

Run the exact-head Project 4 CI matrix, including Windows PowerShell/junction and PowerShell 7/5.1 parsing plus Python 3.10–3.14 unit and CLI checks. Do not mark the cycle verified until all six jobs pass on the final head.

## Preservation

No UI interaction, focus, typing, Enter, navigation, message access, local runtime, Bridge, scheduler, Chrome/UIA session, SQLite, Ollama or installed-file changes. No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged, stacked directly on Project 4 Spiral cycle 428 (#885). No merge to `main`.
