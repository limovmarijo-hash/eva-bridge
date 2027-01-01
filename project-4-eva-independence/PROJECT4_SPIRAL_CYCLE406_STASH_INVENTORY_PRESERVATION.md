# Slobodna Eva — Spiral cycle 406: preserve the complete stash inventory after recovery drop

## Finding

Cycle 405 verified that a successful-looking `git stash drop` must actually remove the exact recovery stash. The adjacent concurrency boundary is an inventory change between resolving the recovery stash's numeric selector and Git applying that selector. A stale `stash@{n}` can remove a different stash; checking only that the recovery SHA is absent can then miss the loss of a pre-existing stash.

## Change and regression

After the drop, the consumer now compares the complete ordered stash identity list with the post-apply inventory minus exactly the recovery SHA. Any additional removal, insertion or reorder fails closed with `activation_receipt_stash_failed`; the final receipt push is not attempted.

The deterministic synthetic repository regression interleaves a second stash-drop operation after the recovery stash index is resolved. It confirms the consumer detects the changed inventory, preserves the restored worktree state, and does not publish the final remote receipt.

## Scope and verification

Narrow production postcondition plus deterministic regression, documentation and dedicated exact-head CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Dedicated CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 405 (#840). No merge to main. Do not mark verified until all six exact-head CI jobs pass.
