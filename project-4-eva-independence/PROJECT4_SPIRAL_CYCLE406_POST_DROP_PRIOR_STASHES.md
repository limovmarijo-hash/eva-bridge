# Slobodna Eva — Spiral cycle 406: preserve prior stashes after recovery drop

## Finding

Cycle 405 verifies that a successful stash-drop command actually removes the exact recovery stash. Its post-drop check still accepted an incomplete successful inventory that omitted a pre-existing user stash. That would allow the receipt push to proceed despite loss of proof that all prior stash identities were preserved.

## Change and regression

After the recovery stash is dropped, the consumer now requires both conditions: the exact recovery stash is absent, and every pre-existing stash SHA captured before recovery remains present. Any missing identity or inventory-read failure fails closed with activation_receipt_stash_failed; the final recovery receipt push is not attempted.

The deterministic synthetic local/bare-repository regression performs a real recovery-stash drop, then simulates a successful but incomplete post-drop inventory omitting one pre-existing stash. It verifies fail-closed behavior, restored staged/unstaged/untracked work, preservation of both real pre-existing stash identities, the exact local receipt, and an unchanged remote ref.

## Scope and verification

One narrow production guard plus deterministic regression, documentation, and dedicated exact-head CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Dedicated CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 405 (#840). No merge to main.
