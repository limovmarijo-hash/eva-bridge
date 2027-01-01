# Slobodna Eva — Spiral cycle 376: normalize completed recovery stash-drop timeout

## Finding

Cycle 375 normalized a timeout reported after the recovery stash-list inventory completed. The next cleanup operation, `git stash drop`, still normalized `OSError` and `RuntimeError` but omitted `subprocess.TimeoutExpired`.

The drop may already have removed the recovery stash before its wrapper reports a timeout. At that point the work has been restored to the worktree/index, so retrying apply or dropping another stash would be unsafe. The caller must receive the established `BridgeError("activation_receipt_stash_failed")` contract.

## Correction

- Normalize `subprocess.TimeoutExpired` at this single recovery stash-drop boundary.
- Do not retry stash apply/drop when the cleanup outcome is ambiguous.
- Add a synthetic local/bare repository regression that performs the real stash drop and only then injects a timeout.
- Verify staged, unstaged and untracked work remains restored; two pre-existing stash identities remain unchanged; the receipt remains local while the remote ref is unchanged; and retry publishes the receipt without repeating stash operations.

## Verification gate

The dedicated exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark the cycle verified until all six jobs pass on the final head and the cycle-376 regression is visible as passing in the logs.

## Scope and safety

One exception tuple, one synthetic regression, one cycle note and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies or Project 2 behavior changed. Draft/unmerged. No merge to main.
