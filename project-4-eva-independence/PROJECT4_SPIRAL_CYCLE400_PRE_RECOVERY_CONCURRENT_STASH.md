# Slobodna Eva — Spiral cycle 400: stash arrives before recovery push

## Finding

Cycle 398 proves an independent stash created after EVA's recovery stash push is not mistaken for EVA's stash. The complementary interleaving is a concurrent stash created after EVA captures its prior-stash inventory but immediately before EVA performs its own recovery stash push.

## Regression

A synthetic local/bare repository injects an independent stash at that exact boundary. EVA must identify its own event-scoped stash, restore staged/unstaged/untracked work, remove only its own recovery stash, preserve the concurrent stash and both pre-existing stash identities, and publish the exact receipt.

## Scope and verification

Test/documentation/CI only; no production recovery logic, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head. Draft/unmerged; stacked directly on Spiral cycle 399 (#831). No merge to main.
