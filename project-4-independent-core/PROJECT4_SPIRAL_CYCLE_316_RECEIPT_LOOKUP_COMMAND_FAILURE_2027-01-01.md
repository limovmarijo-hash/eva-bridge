# Slobodna Eva — Spiral cycle 316: receipt lookup command failure

## Purpose

Cover a distinct failure boundary in `ActivationConsumer._publish_receipt`: the initial remote fetch succeeds, but the subsequent `git ls-tree` receipt lookup returns a non-zero exit status.

Cycle 309 covers a timeout during the same lookup. This cycle verifies the explicit non-zero-return-code path and its `activation_receipt_lookup_failed` fail-closed error.

## Regression

A temporary local repository and bare remote are initialized and synchronized. The test then creates staged, unstaged, unrelated staged, and untracked local work before invoking receipt publication. It injects a non-zero `git ls-tree` result only after allowing the actual `git fetch` to complete.

The regression verifies:

- exactly one fetch followed by one receipt lookup is attempted;
- the lookup failure is surfaced as `BridgeError("activation_receipt_lookup_failed")`;
- no receipt file is created, committed, or pushed;
- HEAD and the remote-tracking ref remain unchanged;
- staged and unstaged diffs, untracked content, and stash state are preserved exactly.

This is distinct from cycle 307 (fetch command failure), cycle 308 (pre-publication fetch timeout), cycle 309 (receipt lookup timeout), and cycles 313–315 (accepted receipt push and subsequent retry failures).

## Scope and safety

Test-only regression using temporary repositories and synthetic receipt data. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed.

## Verification

Require exact-head compilation and the full consumer unit suite on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to `main`.
