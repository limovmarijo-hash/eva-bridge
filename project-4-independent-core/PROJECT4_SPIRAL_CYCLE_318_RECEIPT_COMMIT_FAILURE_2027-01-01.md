# Slobodna Eva — Spiral cycle 318: receipt commit failure and safe retry

## Purpose

Cover the next local receipt-publication boundary after cycle 317: the receipt file is successfully written and staged, but the receipt-specific `git commit --only` command fails.

## Regression

A temporary local repository and bare remote are initialized with pre-existing staged, unstaged, and untracked work. The test injects a failure only for the receipt commit command.

The regression verifies:

- fetch and receipt-specific staging complete before the injected commit failure;
- the failure propagates without any push or new commit;
- the new receipt remains staged and is the only additional staged path;
- HEAD, remote-tracking ref, pre-existing staged and unstaged diffs, untracked content, and stash state are preserved;
- a later retry commits and publishes the same receipt exactly once;
- the resulting receipt commit has the original HEAD as its parent and unrelated local work remains unchanged.

This is distinct from cycle 317 (receipt-specific `git add` failure), cycle 316 (remote receipt lookup command failure), and cycles 310–315 (receipt push/rebase/retry boundaries).

## Scope and safety

Test-only regression using temporary repositories and synthetic receipt data. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed.

## Verification

Require exact-head compilation and the full consumer unit suite on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to `main`.
