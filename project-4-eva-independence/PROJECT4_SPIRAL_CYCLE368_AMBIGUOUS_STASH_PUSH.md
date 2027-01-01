# Slobodna Eva — Spiral cycle 368: preserve pre-existing stashes after ambiguous recovery stash push

## Finding

Cycle 367 verified the ambiguous wrapper outcome where `git stash push --include-untracked` completes successfully but the wrapper raises `RuntimeError`. The recovery path compares the post-command stash inventory with a pre-command snapshot, then restores and drops only the newly created recovery stash.

The cycle-367 regression began with an empty stash inventory. The adjacent unverified condition is the same ambiguous outcome when the repository already contains unrelated user stashes.

## Regression

Add a synthetic temporary local/bare repository test that:
- creates two pre-existing stashes with distinct payloads;
- adds staged, unstaged and untracked work for a receipt retry;
- makes the initial receipt push fail;
- lets the real recovery stash push complete, then makes the wrapper report `RuntimeError`;
- verifies the exact receipt is published, all staged/unstaged/untracked work is restored, the newly created recovery stash is removed, and both pre-existing stash identities and payloads remain unchanged.

This is test-only coverage. No production consumer behavior is changed.

## Verification gate

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark the cycle verified until all six jobs pass on the final head and the cycle-368 regression is visible as passing in the logs.

## Scope and safety

One focused synthetic regression, one cycle note, and dedicated CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies, or Project 2 trading behavior changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 367 (#777). No merge to main.
