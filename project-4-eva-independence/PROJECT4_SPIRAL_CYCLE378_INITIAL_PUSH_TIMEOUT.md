# Slobodna Eva — Spiral cycle 378: normalize completed initial receipt-push timeout

## Finding

Cycle 377 normalized a timeout after the final recovery push. The initial receipt push still handled process-launch failure separately and routed nonzero Git exits into recovery, but omitted `subprocess.TimeoutExpired`. Git may have completed publishing the receipt before the caller observes the timeout.

## Correction

- Normalize only `OSError` and `subprocess.TimeoutExpired` at the initial push boundary as the existing `BridgeError("activation_receipt_push_failed")` contract.
- Preserve the existing `RuntimeError` path that performs recovery after a rejected/non-fast-forward push.
- Add a synthetic local/bare repository regression that performs the real initial push before injecting timeout.
- Verify the exact remote receipt is present, staged/unstaged/untracked work and two pre-existing stash identities are unchanged, and retry detects the published receipt without another push or stash operation.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-378 regression must pass before marking the cycle verified.

## Scope and safety

One exception tuple, one synthetic regression, one cycle note and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies or Project 2 behavior changed. Draft/unmerged. No merge to main.
