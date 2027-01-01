# Slobodna Eva — Spiral cycle 383: normalize initial receipt-add command rejection

## Finding

Cycle 379 normalized an ambiguous timeout at the initial receipt `git add -- <receipt>` boundary. A separate source audit found that the shared command wrapper raises `RuntimeError` when Git returns a nonzero exit code, and that outcome still escaped the stable `BridgeError("activation_receipt_stage_failed")` contract.

## Correction

- Normalize `RuntimeError` alongside `OSError` and `subprocess.TimeoutExpired` at this single initial receipt-add boundary.
- Preserve the existing staged-path inspection and receipt-only commit behavior.
- Add a synthetic local/bare repository regression that rejects the first add before its side effect.
- Verify the receipt remains recoverable as an untracked file, unrelated staged/unstaged/untracked work and existing stash identities remain unchanged, and retry stages, commits and publishes the exact receipt exactly once without stash operations.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-383 regression must pass before marking the cycle verified.

## Scope and safety

One exception tuple, one synthetic regression, one cycle note and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies or Project 2 behavior changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 382 (#798). No merge to main.
