# Slobodna Eva — Spiral cycle 405: verify recovery-stash removal after successful drop

## Finding

Cycle 404 closes the boundary where the post-apply stash inventory omits a recovery stash that still exists. The next adjacent boundary is a git stash drop command that reports success but has no effect. Without a post-drop identity check, the consumer would proceed to publish the recovery receipt while retaining the event-scoped recovery stash.

## Change and regression

After a successful stash-drop command, the consumer now reads the stash inventory again and requires the exact recovery-stash SHA to be absent. An inventory read failure or a still-present SHA fails closed with activation_receipt_stash_failed; the final recovery receipt push is not attempted.

A synthetic local/bare repository allows the real recovery stash to be created and applied, then simulates a successful drop-command response without performing the drop. The regression verifies that the post-drop inventory detects the retained stash, staged/unstaged/untracked work remains restored, the recovery stash and both pre-existing stash identities remain intact, the exact local receipt is preserved, and the remote ref remains unchanged.

## Scope and verification

One narrow production guard plus deterministic regression, documentation, and dedicated exact-head CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Dedicated CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 404 (#839). No merge to main.
