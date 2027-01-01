# Slobodna Eva — Spiral cycle 409: reconcile ambiguous stash-store outcomes

## Finding

Cycle 408 prevents an unsafe top-insertion repair when a missing pre-existing stash is not a prefix of the expected remaining inventory. One adjacent boundary remained: `git stash store` may complete its side effect, then the shared command wrapper may report `RuntimeError` or timeout. Immediately treating that exception as proof that no restoration occurred leaves the inventory state unverified.

## Change

The recovery path now stops issuing further store commands after the first ambiguous command result, but always re-reads and validates the complete ordered stash inventory. A verified exact restoration is still treated as a concurrent mutation: the operation fails closed with `activation_receipt_stash_failed` and does not publish the final receipt. An incomplete or malformed inventory also fails closed. No blind retry of an ambiguous store command is performed.

## Regression coverage

A deterministic local Git repository verifies:
- a store side effect that completes before the wrapper raises `RuntimeError` is reconciled by an independent inventory read;
- the restored SHA/subject ordering exactly matches the expected inventory;
- a command rejected before its side effect is not misreported as a completed repair;
- no second store attempt is made after an ambiguous result.

The complete Project 4 consumer and Spiral regression suite runs on Windows and Python 3.10–3.14 in dedicated exact-head CI.

## Scope and safety

Narrow recovery reconciliation, deterministic tests, documentation and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 408 (#845). No merge to main. Do not mark verified until all six exact-head CI jobs pass.
