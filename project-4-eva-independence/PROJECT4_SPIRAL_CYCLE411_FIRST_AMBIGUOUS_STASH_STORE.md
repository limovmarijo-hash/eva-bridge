# Slobodna Eva — Spiral cycle 411: stop after the first ambiguous stash-store outcome

## Finding

Cycle 410 covers an ambiguous error on the second store while restoring a two-entry missing prefix. The complementary boundary is an ambiguous error on the first store: recovery must stop immediately, reconcile the full inventory once, and must not proceed to the next missing entry.

## Regression

A deterministic local Git repository starts with three ordered stashes, removes the two-entry prefix, then allows the first reverse-order `git stash store` to complete before its wrapper raises. The test verifies exactly one store command, a single observed partial restoration, no retry of the remaining entry, and the stable fail-closed `activation_receipt_stash_failed` contract.

This is a focused complement to cycle 410, not a production behavior change.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

Regression test, documentation and dedicated CI only. No production recovery code, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 410 (#850). No merge to main.
