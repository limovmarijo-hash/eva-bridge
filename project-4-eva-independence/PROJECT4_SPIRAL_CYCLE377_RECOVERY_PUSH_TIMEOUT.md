# Slobodna Eva — Spiral cycle 377: normalize completed recovery receipt-push timeout

## Finding

Cycle 376 normalized a timeout reported after recovery stash cleanup. The final recovery `git push` still normalized process-launch and nonzero-exit failures but omitted `subprocess.TimeoutExpired`. A wrapper may report timeout after the remote ref has already advanced and the exact receipt has been published.

## Correction

- Normalize timeout at the final recovery receipt-push boundary as the existing `BridgeError("activation_receipt_push_failed")` contract.
- Do not repeat stash recovery operations after an ambiguous push.
- Add a synthetic local/bare repository regression that performs the real remote push before injecting timeout.
- Verify the remote receipt is present, staged/unstaged/untracked work is restored, prior stash identities are unchanged, and retry detects the remote receipt and returns without another push or stash operation.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-377 regression must pass before marking the cycle verified.

## Scope and safety

One exception tuple, one synthetic regression, one cycle note and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies or Project 2 behavior changed. Draft/unmerged. No merge to main.
