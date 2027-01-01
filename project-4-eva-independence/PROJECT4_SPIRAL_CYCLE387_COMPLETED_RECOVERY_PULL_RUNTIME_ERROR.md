# Slobodna Eva — Spiral cycle 387: completed recovery-pull RuntimeError

## Finding

The recovery pull/rebase boundary already normalizes OSError, RuntimeError and TimeoutExpired. Cycle 364 covers a rejected recovery pull before its side effect; cycle 373 covers a pull that completes before the wrapper reports TimeoutExpired. The remaining ambiguous completed-pull RuntimeError case was not independently exercised.

## Regression

A synthetic local/bare repository first forces the initial receipt push to reject before publication, causing the existing recovery path to create a recovery stash. The real recovery pull/rebase then completes, after which the wrapper injects RuntimeError.

The test verifies:
- the stable BridgeError("activation_receipt_refresh_failed") contract;
- the local receipt commit remains recoverable and the remote remains unchanged at the failure boundary;
- unrelated staged, unstaged and untracked work remains safely in the recovery stash;
- both pre-existing stash identities remain unchanged and the recovery stash remains available;
- retry publishes the exact receipt once without repeating the completed pull or losing work.

Test-only; production source is unchanged.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-387 regression must pass on the final head.

## Scope and safety

No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 386 (#804). No merge to main.
