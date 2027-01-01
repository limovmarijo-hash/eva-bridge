# Slobodna Eva — Spiral cycle 385: align receipt failure regressions

## Finding

Exact-head CI for cycle 384 exposed five stale legacy expectations after the receipt publication boundaries were deliberately normalized to stable BridgeError contracts:
- three older tests expected the raw RuntimeError from rejected receipt add/commit commands;
- cycle 320 expected raw subprocess.TimeoutExpired after a completed receipt commit;
- cycle 321 expected raw subprocess.TimeoutExpired after a completed receipt add.

The production behavior is intentional: callers receive activation_receipt_stage_failed or activation_receipt_commit_failed regardless of whether Git rejects a command or the wrapper reports an ambiguous timeout after the side effect.

## Change

Test-only compatibility alignment:
- assert BridgeError("activation_receipt_stage_failed") for receipt staging rejection and completed-add timeout;
- assert BridgeError("activation_receipt_commit_failed") for receipt commit rejection, completed-commit RuntimeError and completed-commit timeout.

No production source is changed. Existing recovery assertions remain intact, including receipt bytes, idempotent retry, no duplicate commit/push, and preservation of staged, unstaged, untracked work and stashes.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head. In particular, cycles 320, 321, 381–384 and the three legacy command-failure tests must pass.

## Scope and safety

Test-only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 384 (#801). No merge to main.
