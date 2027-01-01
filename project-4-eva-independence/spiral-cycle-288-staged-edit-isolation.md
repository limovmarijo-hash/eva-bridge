# Slobodna Eva — Spiral cycle 288: preserve staged tracked edits during receipt publication

## Finding

Cycle 287 proves that an unrelated staged, untracked file is not committed or pushed with an activation receipt. The same isolation invariant must cover edits to already tracked files: Git index state can contain both staged additions and staged modifications, and receipt publication must leave all unrelated staged work untouched.

## Regression

Extend the temporary local/bare-remote integration test:
- Stage a modification to the already tracked baseline file.
- Also stage an unrelated new file.
- Publish a synthetic activation receipt.
- Verify the remote receives the receipt but retains the original tracked-file content and does not receive the new file.
- Verify both unrelated changes remain staged locally after publication.

This is a test-only follow-up; production receipt logic is unchanged.

## Verification

Run the complete consumer unit test module and compilation on Python 3.10–3.14 and Windows at the exact PR head.

## Safety and scope

Only the focused integration regression, this cycle note, and the exact-head workflow. No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies are changed. Tests use temporary local and bare Git repositories with synthetic receipts only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 287 (#620), not `main`. No merge to `main`.
