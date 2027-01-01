# Slobodna Eva — Spiral cycle 375: normalize completed post-apply stash inventory timeout

## Finding

Cycle 374 normalizes a timeout reported after `git stash apply --index` has completed. The next recovery operation inventories the stash list to resolve the exact recovery stash identity. That read boundary normalized `OSError` and `RuntimeError` but omitted `subprocess.TimeoutExpired`.

The worktree may already be fully restored when the inventory wrapper times out. The consumer must retain the recovery stash and return the established `BridgeError("activation_receipt_stash_failed")` contract rather than leaking a raw timeout or risking a second apply/drop.

## Correction

- Add `subprocess.TimeoutExpired` to the exception tuple at this single post-apply stash-inventory boundary.
- Keep the identified recovery stash; do not retry stash apply or drop it when identity resolution is uncertain.
- Add a synthetic local/bare repository regression that lets the real post-apply `git stash list` complete before injecting the timeout.
- Verify exact staged/unstaged/untracked restoration, preservation of the recovery stash and two prior stash identities, a local receipt with unchanged remote ref, and retry publication without repeating apply/drop.

## Verification gate

The dedicated exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark this cycle verified until all six jobs pass on the final head and the cycle-375 regression is visible as passing in the logs.

## Scope and safety

One exception tuple, one synthetic regression, one cycle note, and dedicated CI only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies, or Project 2 behavior changed. Draft/unmerged. No merge to main.
