# Slobodna Eva — Spiral cycle 399: fail closed on duplicate recovery-stash identity

## Finding

Cycle 398 identifies EVA's recovery stash by the event-scoped subject and requires exactly one new matching stash. The positive concurrency regression proves an unrelated stash with a different subject is preserved. The complementary ambiguity case must prove that two new stashes carrying the same event marker are not resolved by choosing either one.

## Regression

A synthetic local/bare repository forces the initial receipt push to fail, lets EVA create its recovery stash, then injects a second concurrent stash with the same event-scoped subject. The consumer must fail closed with `activation_receipt_stash_failed` before pull/apply/drop or a recovery push.

The test verifies that the remote ref remains unchanged, the exact local receipt remains recoverable, both ambiguous matching stashes and both pre-existing stash identities remain present, the original staged/unstaged/untracked work is retained in EVA's recovery stash, and the concurrent payload remains in its own stash.

## Scope and verification

Test/documentation/CI only; no production recovery logic, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Historical/PAPER-only Project 2 constraints remain unchanged.

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head. Draft/unmerged; stacked directly on Spiral cycle 398 (#830). No merge to main.
