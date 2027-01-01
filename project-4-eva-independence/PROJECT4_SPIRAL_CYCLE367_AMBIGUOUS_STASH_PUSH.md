# Slobodna Eva — Spiral cycle 367: reconcile ambiguous recovery stash creation

## Finding
Cycle 366 normalized a rejected or failed `git stash push --include-untracked` command, but its regression covered only failure before Git created the stash. A wrapper can instead observe Git successfully creating the recovery stash and then raise an error. Treating that outcome as an ordinary pre-creation failure leaves valuable work safely stashed but not restored by a later receipt retry.

## Correction
- After either `OSError` or `RuntimeError` from the recovery stash-push wrapper, inspect the stash inventory against the snapshot taken immediately before the command.
- Continue only when the inventory proves that a new recovery stash was created; the existing subsequent recovery flow then restores and removes that exact stash.
- If no new stash can be established, retain the stable `BridgeError(activation_receipt_stash_failed)` fail-closed behavior.
- Add a synthetic temporary local/bare repository regression in which the real stash command succeeds and the wrapper then reports `RuntimeError`. Verify the exact receipt is published once, staged and untracked work is restored, and no recovery stash remains.

## Verification
Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark the cycle verified until all six jobs pass on the final head and the cycle-367 regression is observed passing in the job logs.

## Scope and safety
One narrow ambiguous-outcome recovery boundary, one synthetic regression, one cycle note, and dedicated CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies, or Project 2 trading behavior changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 366 (#775). No merge to main.
