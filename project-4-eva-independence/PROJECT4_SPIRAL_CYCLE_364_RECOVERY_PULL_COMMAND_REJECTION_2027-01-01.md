# Slobodna Eva — Spiral cycle 364

## Independent validation-boundary gap
Cycle 353 normalized a recovery `git pull --rebase` process-launch `OSError`, but a Git command that starts and exits unsuccessfully raises `RuntimeError` and still escapes the stable `BridgeError(activation_receipt_refresh_failed)` contract at the same recovery boundary.

## Isolated correction
- Normalize both `OSError` and `RuntimeError` from the single recovery pull command as `BridgeError(activation_receipt_refresh_failed)`.
- Preserve the local receipt commit and the recovery stash when refresh fails.
- Add a synthetic temporary local/bare repository regression for a rejected recovery pull command.
- Verify the remote result ref remains unchanged, staged and untracked work remains recoverable in the stash, and retry publishes the exact receipt once without repeating pull, stash-apply, or stash-drop operations.

## Verification
Dedicated exact-head CI compiles the Project 4 tree and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. This cycle is not verified until all six jobs pass on the final head.

## Scope and safety
One narrow exception boundary, one synthetic regression, one cycle note, and dedicated CI. No live activation, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, new dependencies, or trading behavior changed. Draft/unmerged; stacked directly on Spiral cycle 363 (#770). No merge to main.
