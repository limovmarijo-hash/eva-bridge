# Slobodna Eva — Spiral cycle 314: retry fetch timeout after accepted receipt

## Purpose

Cover a distinct ambiguity boundary after cycle 313: the remote accepted the receipt push, the caller observed a timeout, and the next retry cannot refresh its remote-tracking ref because `git fetch` times out.

## Regression

A temporary local repository, bare remote and peer clone reproduce the accepted-after-rebase timeout from cycle 313. The test then injects a timeout on the first fetch of the retry and verifies:

- the timeout propagates (fail-closed);
- no push or additional receipt commit is attempted;
- the remote already contains exactly one receipt commit;
- HEAD, index, staged/unstaged/untracked work and stash state remain unchanged;
- a later retry fetches and acknowledges the existing remote receipt without another push or commit.

This is distinct from cycle 308 (initial fetch timeout before publication), cycle 309 (receipt lookup timeout), and cycle 313 (accepted push followed by successful acknowledgement retry).

## Scope and safety

Test-only, using temporary repositories and synthetic receipt data. No production code, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies changed.

## Verification

Require exact-head unit tests and compile checks on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to `main`.
