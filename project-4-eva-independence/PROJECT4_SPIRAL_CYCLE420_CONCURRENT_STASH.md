# Slobodna Eva — Spiral cycle 420: concurrent stash insertion after preflight

## Finding

Cycle 419 closes the stale-snapshot window that exists before the preflight inventory read. A narrower time-of-check/time-of-use window remains: an independent local Git writer can insert a stash after that preflight succeeds but immediately before the first recovery `git stash store`.

## Regression contract

Use a deterministic temporary Git repository with three ordered stashes. Drop the two newest entries, then interleave an independent writer that inserts a new stash after the recovery helper's preflight `stash list` and immediately before its first `stash store`.

The recovery helper may already have issued that first store when the race becomes observable. It must compare the complete post-store inventory, fail closed on the mismatch, and issue no second store. The regression must prove exactly one store attempt, two helper inventory reads (preflight plus post-store verification), and preservation of the first restored stash, the concurrent stash and payload, and the original surviving stash.

This test does not claim the helper can prevent an independent writer from changing Git state in the final instruction window. It verifies bounded detection and no further mutation after the first observed mismatch.

## Implementation

Regression test and documentation only. Existing per-store full-inventory verification is expected to detect the interleaving; production behavior changes only if the regression exposes a defect.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

No local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama or Project 2 changes. No credentials, paid services or new dependencies. No merge to main. Draft/unmerged, stacked on Spiral cycle 419 (#866).
