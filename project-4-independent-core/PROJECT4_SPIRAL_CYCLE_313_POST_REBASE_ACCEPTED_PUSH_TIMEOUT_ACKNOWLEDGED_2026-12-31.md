# Slobodna Eva — Spiral cycle 313: acknowledge accepted push after rebase timeout

## Purpose

Complete the complementary recovery boundary to cycle 312. The first receipt push is rejected after a concurrent remote advance; recovery rebases the local receipt commit and restores unrelated work; the second push is accepted by the remote, but the caller observes a synthetic timeout after the successful push returns.

## Regression

A temporary local repository, bare remote and peer clone are created. The test verifies:
- a real non-fast-forward rejection on the first push;
- recovery rebases the receipt commit onto the peer commit and restores staged, unstaged and untracked work;
- the recovery push actually publishes the receipt to the bare remote, then raises `subprocess.TimeoutExpired` to simulate an ambiguous caller outcome;
- the remote contains exactly baseline + peer + one receipt commit and the receipt file is present;
- a subsequent retry fetches and recognizes the already-published receipt, performs no second push, and does not create another commit;
- staged/unstaged/untracked work and stash state remain unchanged.

This is distinct from cycle 312, where the post-rebase retry push times out before remote acceptance, and cycle 310, which covers remote acceptance without the intervening rebase.

## Scope and safety

Test-only, using temporary repositories and synthetic receipt data. No production code, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies changed.

## Verification

Require exact-head unit tests and compile checks on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to `main`.
