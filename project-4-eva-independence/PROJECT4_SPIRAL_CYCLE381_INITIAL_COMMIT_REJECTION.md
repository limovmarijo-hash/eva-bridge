# Slobodna Eva — Spiral cycle 381: normalize rejected initial receipt commit

## Finding

Spiral cycle 380 normalized process-launch and timeout failures at the initial receipt-only commit boundary. The shared command wrapper also raises RuntimeError when Git starts successfully but exits nonzero. That rejection currently escapes the stable BridgeError("activation_receipt_commit_failed") contract.

## Correction

- Normalize only OSError, RuntimeError, and subprocess.TimeoutExpired at the initial receipt commit boundary.
- Keep the receipt staged and preserve the exact-receipt verification before publication.
- Add a synthetic local/bare repository regression that rejects the first commit command before it changes HEAD.
- Verify HEAD and remote remain unchanged after rejection, the exact receipt remains staged, unrelated staged/unstaged/untracked work and existing stashes are preserved, and retry commits and publishes the receipt exactly once without stash operations.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-381 regression must pass before marking the cycle verified.

## Scope and safety

One exception tuple, one synthetic regression, one cycle note and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies or Project 2 behavior changed. Draft/unmerged. No merge to main.
