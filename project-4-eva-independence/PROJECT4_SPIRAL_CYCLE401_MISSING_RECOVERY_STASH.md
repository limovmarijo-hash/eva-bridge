# Slobodna Eva — Spiral cycle 401: fail closed when the recovery stash is absent

## Finding

Cycles 398 and 400 prove that unrelated concurrent stashes created on either side of EVA's recovery-stash push are not mistaken for EVA's stash. Cycle 399 proves that duplicate event-scoped stash identities are ambiguous and must fail closed. The complementary failure boundary is when an unrelated stash appears after EVA's pre-operation inventory, but EVA's own stash command fails before creating its event-scoped stash.

## Regression

A synthetic local/bare repository forces the initial receipt push to fail. At the recovery-stash command boundary, a separate writer creates an unrelated stash and the simulated EVA stash command then fails before creating its own stash. The consumer must return `activation_receipt_stash_failed` without pull, apply, drop or a recovery push.

The test verifies that the exact receipt remains recoverable locally, the remote ref is unchanged, the unrelated concurrent stash and both pre-existing stash identities remain intact, and all original staged, unstaged and untracked work remains in its original worktree/index state.

## Scope and verification

Test/documentation/CI only; no production recovery logic, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head. Draft/unmerged; stacked directly on Spiral cycle 400 (#833). No merge to main.
