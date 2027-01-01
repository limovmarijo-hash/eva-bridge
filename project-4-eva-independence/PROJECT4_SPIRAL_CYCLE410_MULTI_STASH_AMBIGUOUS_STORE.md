# Slobodna Eva — Spiral cycle 410: multi-entry ambiguous stash restoration

## Finding

Cycle 409 reconciles a single missing stash prefix entry when `git stash store` completes its side effect but the command wrapper reports an error. The same contract must hold when recovery needs to restore multiple prefix entries: a later store command may fail after earlier entries were restored, may complete its own side effect before reporting an error, or may be rejected before changing the stash inventory.

## Change

This cycle adds deterministic regressions around the existing cycle-409 helper; production recovery behavior is unchanged.

- Two missing prefix entries are restored in reverse order so the original newest-to-oldest stash order is reconstructed.
- If the second store completes and then reports an error, the helper performs one independent full-inventory read, verifies exact identity/order restoration, reports the ambiguous command outcome, and does not issue another store.
- If the second store is rejected before its side effect, the partial inventory remains visible and the helper fails closed rather than claiming successful repair.
- Both paths assert the exact store-call count and complete stash identities/subjects.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. This cycle is not verified until all six jobs pass on the final head.

## Scope and safety

Regression tests, documentation and dedicated CI only. No production code, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 409 (#848). No merge to main.
