# Slobodna Eva — Spiral cycle 379: normalize completed initial receipt staging timeout

## Finding

Cycle 378 closed the initial receipt-push timeout boundary. A source audit found the preceding `git add -- <receipt>` boundary still caught only `OSError`, even though the shared command wrapper can raise `subprocess.TimeoutExpired` after Git has already staged the receipt.

## Correction

- Normalize only `OSError` and `subprocess.TimeoutExpired` at the initial receipt-add boundary as the existing `BridgeError("activation_receipt_stage_failed")` contract.
- Preserve the existing staged-path verification and `git commit --only` behavior.
- Add a synthetic local/bare repository regression that performs the real `git add` before injecting timeout.
- Verify the receipt is staged, unrelated staged/unstaged/untracked work is preserved, the remote remains unchanged until retry, and retry commits/publishes the exact receipt once without stash operations.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-379 regression must pass before marking the cycle verified.

## Scope and safety

One exception tuple, one synthetic regression, one cycle note and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies or Project 2 behavior changed. Draft/unmerged. No merge to main.
