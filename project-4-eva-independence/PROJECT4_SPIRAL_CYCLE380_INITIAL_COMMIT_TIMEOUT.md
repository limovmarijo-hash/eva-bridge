# Slobodna Eva — Spiral cycle 380: normalize completed initial receipt commit timeout

## Finding

Cycle 379 closed the initial receipt-staging timeout boundary. The next adjacent command, git commit --only -- receipt, still normalized only OSError. The shared command wrapper can raise subprocess.TimeoutExpired after Git has already created the receipt commit.

## Correction

- Normalize only OSError and subprocess.TimeoutExpired at the initial receipt-commit boundary to the existing BridgeError("activation_receipt_commit_failed") contract.
- Preserve the exact-receipt HEAD verification and subsequent push behavior.
- Add a synthetic local/bare repository regression that performs the real receipt-only commit before injecting timeout.
- Verify the local HEAD contains the exact receipt, the remote remains unchanged until retry, unrelated staged/unstaged/untracked work and existing stashes are preserved, and retry publishes the existing commit once without a second commit or stash operation.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-380 regression must pass before marking the cycle verified.

## Scope and safety

One exception tuple, one synthetic regression, one cycle note and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies or Project 2 behavior changed. Draft/unmerged. No merge to main.
