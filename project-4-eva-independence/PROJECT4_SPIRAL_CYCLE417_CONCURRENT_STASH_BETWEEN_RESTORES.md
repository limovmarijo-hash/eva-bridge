# Slobodna Eva — Spiral cycle 417: concurrent stash mutation between verified restores

## Finding

Cycle 416 proves that each successful stash-store command is checked before the next restore. A separate race remains worth pinning: another local Git writer can insert a stash after the first restore has been verified but before the next missing prefix entry is stored.

## Regression contract

A deterministic local repository starts with three ordered stashes and drops the two newest entries. The helper restores the first missing entry and verifies the intermediate inventory. Immediately before the second stash-store command, the test simulates an independent writer creating a new stash.

The helper must:
1. perform no more than the two already-entered restore commands;
2. compare the post-second-store inventory with the exact expected suffix;
3. fail closed with `activation_receipt_stash_failed` when the concurrent identity changes ordering;
4. preserve the concurrent stash and both original stash identities; and
5. retain the concurrent stash payload, without publishing or claiming a recovery receipt.

The test inspects the actual local Git stash inventory and the concurrent stash payload after leaving the mocked boundary.

## Interpretation

This is a concurrency regression, not a production-code change. It demonstrates that a concurrent stash insertion cannot be mistaken for the expected ordered recovery state. The helper stops on the first observed mismatch; no automatic cleanup of the concurrent writer's data is attempted.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

Test, documentation and dedicated CI only. No stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies are changed. No merge to main.
