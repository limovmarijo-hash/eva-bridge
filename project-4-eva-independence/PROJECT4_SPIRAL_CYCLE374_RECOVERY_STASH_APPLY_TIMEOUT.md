# Slobodna Eva — Spiral cycle 374: normalize completed recovery stash-apply timeout

## Finding

Cycle 373 normalizes a timeout after the recovery `git pull --rebase` boundary. The next recovery boundary, `git stash apply --index`, normalized process-launch and command-rejection failures but omitted `subprocess.TimeoutExpired`. A wrapper can report a timeout after Git has already restored staged, unstaged, and untracked work.

## Change

- Normalize `subprocess.TimeoutExpired` at this single stash-apply boundary to the existing `BridgeError("activation_receipt_stash_failed")` contract.
- Keep the identified recovery stash rather than attempting a second apply or dropping it.
- Add a synthetic local/bare repository regression that allows the real stash apply to finish before injecting the timeout.
- Verify the original staged/unstaged/untracked work is restored exactly, the recovery stash and two pre-existing stash identities remain intact, the receipt remains local while the remote ref is unchanged, and an idempotent retry publishes the receipt without reapplying or dropping the stash.

## Verification gate

The dedicated exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark this cycle verified until all six jobs pass on the final head and the cycle-374 regression is visible as passing in the logs.

## Scope and safety

One exception tuple, one synthetic regression, one cycle note, and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies, or Project 2 behavior changed. Draft/unmerged. No merge to main.
