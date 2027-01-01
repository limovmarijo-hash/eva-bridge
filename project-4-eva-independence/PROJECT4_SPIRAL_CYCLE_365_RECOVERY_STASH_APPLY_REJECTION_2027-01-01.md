# Slobodna Eva — Spiral cycle 365

## Independent recovery-boundary gap
Cycle 364 normalized a recovery git pull --rebase command rejection, but the immediately following git stash apply --index boundary still normalized only process-launch OSError. A Git command that starts and exits unsuccessfully raises RuntimeError and escapes the stable BridgeError(activation_receipt_stash_failed) contract.

## Isolated correction
- Normalize both OSError and RuntimeError from the single recovery stash-apply command.
- Inject a synthetic initial receipt-push rejection followed by a rejected recovery stash-apply command.
- Verify the local receipt remains committed, the remote result ref remains unchanged, and staged plus untracked work remains recoverable in the retained stash.
- Verify retry publishes the exact receipt once without repeating pull, stash-apply, or stash-drop operations.
- Restore the retained stash explicitly in the regression and verify staged and untracked content.

## Verification
Dedicated exact-head CI compiles the Project 4 tree and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. This cycle is not verified until all six jobs pass on the final head.

## Scope and safety
One narrow exception boundary, one synthetic regression, one cycle note, and dedicated CI. No live activation, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, new dependencies, or trading behavior changed. Draft/unmerged; stacked directly on Spiral cycle 364 (#771). No merge to main.
