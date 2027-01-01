# Slobodna Eva — Spiral cycle 412: first stash-store rejection before side effect

## Finding

Cycle 411 verifies the first reverse-order `git stash store` completing its side effect before the wrapper raises. Cycle 410 verifies a later store rejected before its side effect. The remaining adjacent boundary is rejection of the **first** store before any side effect.

## Regression contract

A deterministic local Git repository starts with three ordered stashes, removes the two-entry prefix, and makes the first reverse-order store fail before invoking Git. The helper must:

1. issue exactly one store command;
2. read the complete stash inventory exactly once after the failure;
3. stop without attempting the remaining missing entry;
4. preserve the unchanged remaining stash inventory; and
5. fail closed with the stable `activation_receipt_stash_failed` contract.

This is a test-only boundary check. It does not change production recovery behavior.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

Regression test, documentation and dedicated CI only. No production recovery code, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 411 (#851). No merge to main.
