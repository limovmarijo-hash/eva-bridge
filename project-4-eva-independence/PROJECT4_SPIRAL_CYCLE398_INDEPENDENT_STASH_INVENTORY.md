# Slobodna Eva — Spiral cycle 398: independent stash inventory mutation

## Finding

The recovery path previously selected the first stash SHA absent from the pre-operation inventory. A separate writer can create an unrelated stash after EVA creates its recovery stash but before the post-operation inventory is read. The unrelated stash then becomes the newest entry and can be mistakenly applied and dropped.

## Change

The recovery path now identifies its own stash by the unique event-scoped subject `EVA receipt retry {event_id}`, while still requiring that the SHA was absent from the pre-operation inventory. It fails closed unless exactly one matching recovery stash is found.

## Regression

A synthetic local/bare repository injects an independent stash immediately after the real recovery stash push and before inventory. The test verifies that EVA restores the exact staged, unstaged and untracked user work, removes only its own recovery stash, preserves the independently created stash and both pre-existing stash identities, and publishes the exact receipt.

## Verification gate

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head.

## Scope and safety

A narrow recovery-stash identity hardening plus a synthetic regression. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 397 (#828). No merge to main.
