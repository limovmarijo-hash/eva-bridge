# Project 4 — Spiral cycle 326: recover after completed receipt verification timeout

## Finding

Cycle 325 verifies that the exact receipt bytes exist in HEAD before pushing. One ambiguous-completion boundary remains: the git show HEAD:<receipt> subprocess can finish successfully and return the exact bytes, while the caller receives a timeout before it can observe that result. The receipt commit is then local but not yet published.

## Regression

A temporary local/bare repository test executes the real git show HEAD:<receipt> verification and then injects subprocess.TimeoutExpired after the child has completed. It verifies that the first attempt performs no push, the local HEAD contains the exact receipt commit, and the remote-tracking ref remains unchanged. A retry must recognize the already committed receipt, avoid creating another commit, push exactly once, and leave local HEAD equal to the remote branch.

## Scope and safety

Test-only. No production behavior, live activation, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies changed. All repositories are temporary and local. The test exercises an ambiguous subprocess-completion boundary; it does not claim that a real timeout necessarily means the process completed.

Draft/unmerged; stacked on Spiral cycle 325 (#693), not main. No merge to main. Exact-head CI is required on Python 3.10–3.14 and Windows.
