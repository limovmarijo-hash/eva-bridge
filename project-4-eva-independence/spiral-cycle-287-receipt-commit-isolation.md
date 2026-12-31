# Slobodna Eva — Spiral cycle 287: isolate receipt commits

## Finding

Receipt publication stages the event receipt, then checks whether the index has any staged changes. If an unrelated file was already staged in the relay working tree, the ordinary `git commit` commits that unrelated file together with the receipt and pushes both to the result branch. Receipt publication must not publish pre-existing caller changes.

## Change

Commit only the receipt path with Git's path-limited `commit --only` form. Preserve unrelated staged changes in the local index and keep the existing receipt conflict checks, atomic receipt write, and configured-branch push behavior.

## Regression

An integration test creates a temporary local/bare remote pair, stages an unrelated file, publishes a synthetic receipt, and verifies that the remote receives the receipt but not the unrelated file; the unrelated file remains staged locally.

## Verification

Run the complete consumer unit test module and compilation on Python 3.10–3.14 and Windows.

## Safety and scope

Only receipt commit scoping, its regression, this cycle note, and the exact-head workflow. No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary repositories and synthetic receipts only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 286 (#618), not `main`. No merge to `main`.
