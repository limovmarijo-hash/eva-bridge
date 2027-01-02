# Slobodna Eva — Spiral cycle 418: concurrent stash drop between verified restores

## Finding

Cycle 417 proves that a concurrent stash insertion between individually verified prefix restorations is detected and preserved. The adjacent destructive race is a separate local Git writer dropping an older, still-expected stash after the first prefix restore has been verified but before the next restore command.

## Regression contract

A deterministic local repository starts with three ordered stashes and drops the two newest entries. The helper restores and verifies the first missing prefix entry. Immediately before the second store, the test simulates an independent writer dropping the remaining older stash.

The helper must:

1. issue no more than the two restore commands already entered;
2. reconcile the complete actual inventory after the second store;
3. fail closed with `activation_receipt_stash_failed` when the expected suffix is no longer present;
4. avoid another repair attempt or an unverified success/receipt; and
5. leave the concurrently modified stash inventory as observed, without pruning Git objects.

The test independently checks the actual stash list, surviving stash payloads, and continued availability of the dropped stash commit object by its SHA.

## Interpretation

This is a concurrency regression, not a production-code change. It verifies that a concurrent deletion cannot be mistaken for successful recovery and that the helper does not continue issuing stash-store commands after detecting the mismatch. It cannot reverse the independent writer's drop; it must report the failure without making the situation less predictable.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

Test, documentation and dedicated CI only. No production recovery code, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies are changed. No merge to main.
