# Slobodna Eva — Spiral cycle 370: normalize post-stash inventory timeout

## Finding

Cycle 369 normalizes a timeout from `git stash push --include-untracked` and reconciles ambiguous outcomes against the pre-command stash inventory. The immediately following `git stash list --format=%H` is the evidence boundary that identifies the newly created recovery stash. Its handler normalized `OSError` and `RuntimeError`, but omitted `subprocess.TimeoutExpired`.

If the inventory command times out, the recovery stash may already contain all staged, unstaged, and untracked work. The consumer must fail closed with the stable `BridgeError(activation_receipt_stash_failed)` contract rather than leak a raw timeout or guess at stash identity.

## Correction

- Add `subprocess.TimeoutExpired` to the exception tuple for this single post-push stash-inventory read.
- Keep the existing fail-closed behavior; do not infer a stash identity when inventory could not be read.
- Add a synthetic local/bare repository regression with two unrelated pre-existing stashes and staged, unstaged, and untracked retry work.
- The regression lets the real post-push stash inventory complete and then raises `TimeoutExpired`, verifies the local receipt remains unpublished and the recovery stash is retained, retries receipt publication, explicitly restores the exact recovery stash, and verifies all original work plus both prior stash identities/payloads.

## Verification gate

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark the cycle verified until all six jobs pass on the final head and the cycle-370 regression is visible as passing in the logs.

## Scope and safety

One exception tuple at one recovery inventory boundary, one focused synthetic regression, one cycle note, and dedicated CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies, or Project 2 trading behavior changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 369 (#780). No merge to main.
