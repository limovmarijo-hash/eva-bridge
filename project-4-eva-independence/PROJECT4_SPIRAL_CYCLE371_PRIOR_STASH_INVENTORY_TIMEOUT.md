# Slobodna Eva — Spiral cycle 371: normalize prior stash inventory timeout

## Finding

Cycle 370 normalizes a timeout while reading the stash inventory after an ambiguous recovery stash push. A separate earlier read obtains the pre-push stash identities before any stash mutation. That pre-command inventory handler normalized process-launch and command-rejection failures but omitted `subprocess.TimeoutExpired`.

If this read times out, the consumer cannot safely identify which stashes predate recovery. The safe behavior is to fail closed before attempting `git stash push`, preserving all staged, unstaged, untracked work and existing stash entries in place.

## Correction

- Add `subprocess.TimeoutExpired` to the exception tuple for the pre-stash inventory read only.
- Keep the existing stable `BridgeError(activation_receipt_stash_failed)` contract.
- Add a synthetic local/bare repository regression with two unrelated pre-existing stashes and staged, unstaged, and untracked work.
- Inject the timeout before the inventory command runs; verify no recovery stash push occurs, the worktree/index and stash identities remain unchanged, the local receipt remains unpublished, and a clean retry publishes the receipt without changing local work.

## Verification gate

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark the cycle verified until all six jobs pass on the final head and the cycle-371 regression is visible as passing in the logs.

## Scope and safety

One exception tuple at one pre-mutation inventory boundary, one focused synthetic regression, one cycle note, and dedicated CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies, or Project 2 trading behavior changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 370 (#781). No merge to main.
