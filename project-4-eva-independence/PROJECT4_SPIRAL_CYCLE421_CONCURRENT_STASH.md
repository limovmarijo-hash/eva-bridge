# Slobodna Eva — Spiral cycle 421: concurrent stash insertion between restores

## Finding

Cycle 420 covers an independent stash insertion after the initial preflight and immediately before the first recovery store. A second adjacent window exists after one restored prefix entry has passed its full-inventory verification but before the next store.

## Regression contract

Use a deterministic temporary Git repository with three ordered stashes. Drop the two newest entries so recovery must restore a two-entry missing prefix. After the first restore has passed its post-store inventory check, interleave an independent writer that inserts a new stash immediately before the second recovery `git stash store`.

The second store may already have occurred when the race becomes observable. The helper must compare the complete inventory, fail closed, and stop without a third store. The regression proves the exact store count, inventory-read count, ordered stash identities, and recoverability of all four payloads: both restored originals, the concurrent writer's stash, and the original surviving stash.

This is a detection-and-bounded-mutation test, not a claim that the helper can prevent an independent writer from changing Git state in the final instruction window.

## Implementation

Test and documentation only. No production recovery behavior changes unless the regression exposes a defect. The existing per-store full-inventory verification is expected to detect the interleaving after the second store.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on this final head.

## Scope and safety

No local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama or Project 2 changes. No credentials, paid services or new dependencies. No merge to main. Draft/unmerged, stacked on Spiral cycle 420 (#868).
