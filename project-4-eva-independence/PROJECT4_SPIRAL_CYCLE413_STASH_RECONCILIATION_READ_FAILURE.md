# Slobodna Eva — Spiral cycle 413: stash reconciliation inventory read failure

## Finding

Cycles 409–412 cover successful, ambiguous, and rejected stash-store outcomes for one- and two-entry prefix restoration. The remaining boundary is failure of the independent full-inventory read that follows an ambiguous store outcome.

## Regression contract

A deterministic local Git repository starts with three ordered stashes and removes the two-entry prefix. The first reverse-order stash-store command completes its side effect, then its wrapper reports an error. The subsequent full-inventory reconciliation is made to fail.

The helper must:
1. issue exactly one store command;
2. attempt exactly one complete inventory reconciliation;
3. stop without trying the remaining missing entry;
4. fail closed with the stable `activation_receipt_stash_failed` contract; and
5. leave the observed partial stash inventory intact rather than attempting an unverified repair.

The test checks the actual stash inventory after the injected failures, outside the mocked command boundary.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

Regression test, documentation and dedicated exact-head CI only. No production recovery code, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 412 (#852). No merge to main.
