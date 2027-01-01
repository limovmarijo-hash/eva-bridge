# Slobodna Eva — Spiral cycle 388: completed recovery stash-apply RuntimeError

## Finding

The recovery stash-apply boundary already normalizes OSError, RuntimeError and TimeoutExpired. Cycle 365 covers a rejected apply before its side effect; cycle 374 covers an apply that completes before the wrapper reports TimeoutExpired. The remaining ambiguous completed-apply RuntimeError case was not independently exercised.

## Regression

A synthetic local/bare repository first forces the initial receipt push to reject before publication, causing the existing recovery path to create a recovery stash. The real recovery pull/rebase and stash apply then complete, after which the wrapper injects RuntimeError.

The test verifies:
- the stable BridgeError("activation_receipt_stash_failed") contract;
- the exact local receipt commit remains recoverable and the remote remains unchanged at the failure boundary;
- staged, unstaged and untracked work is restored to its original status;
- the recovery stash remains available after apply, and both pre-existing stash identities remain unchanged;
- retry publishes the exact receipt once without repeating pull, apply or stash operations.

Test-only; production source is unchanged.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-388 regression must pass on the final head.

## Scope and safety

No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 387 (#805). No merge to main.
