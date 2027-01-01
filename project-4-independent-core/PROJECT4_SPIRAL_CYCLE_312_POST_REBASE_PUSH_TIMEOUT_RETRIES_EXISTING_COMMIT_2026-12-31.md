# Slobodna Eva — Spiral cycle 312: retry after post-rebase push timeout

## Purpose

Cover the second ambiguous push boundary: the first receipt push is rejected because another writer advanced the remote, recovery rebases the local receipt commit and restores unrelated work, but the recovery push times out before remote acceptance.

## Regression

A temporary local repository, bare remote and peer clone are created. The peer advances the remote branch after the local clone's baseline. The consumer then:
- creates a receipt commit while staged, unstaged and untracked local work exists;
- encounters a real non-fast-forward rejection on the first push;
- stashes local work, rebases the receipt commit onto the peer's remote commit, and restores the local work;
- receives a synthetic `subprocess.TimeoutExpired` on the second push, before the remote accepts it.

The test verifies that the remote still has only its baseline and peer commits, the receipt is absent remotely, the local receipt commit is based on the peer commit, and staged/unstaged/untracked work plus the stash list are restored exactly.

A subsequent retry must fetch, recognize the already-committed local receipt, avoid creating a second commit, and push that same commit once. The remote must then contain exactly three commits: baseline, peer update and one receipt.

## Scope and safety

Test-only, using temporary repositories and synthetic receipt data. No production code, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies changed.

## Verification

Require the exact-head consumer unit suite and compile checks on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to `main`.
