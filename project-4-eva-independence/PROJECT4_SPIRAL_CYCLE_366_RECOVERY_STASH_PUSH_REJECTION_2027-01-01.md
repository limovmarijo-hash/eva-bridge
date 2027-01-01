# Slobodna Eva — Spiral cycle 366

## Independent recovery-boundary gap
Cycle 365 normalized recovery `git stash apply --index` command rejection, but the preceding recovery `git stash push --include-untracked` boundary still normalized only process-launch `OSError`. A Git command that starts and exits unsuccessfully raises `RuntimeError` and could escape the stable `BridgeError(activation_receipt_stash_failed)` contract.

## Isolated correction
- Normalize both `OSError` and `RuntimeError` from the single recovery stash-push command.
- Inject a synthetic initial receipt-push rejection followed by a rejected recovery stash-push command.
- Verify the local receipt remains committed, the remote result ref remains unchanged, and staged plus untracked work remains in the worktree when the stash command is rejected before creating a stash.
- Verify retry creates and restores the recovery stash, publishes the exact receipt once, and leaves no residual stash or lost work.

## Verification
Dedicated exact-head CI compiles the Project 4 tree and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. This cycle is not verified until all six jobs pass on the final head.

## Scope and safety
One narrow exception boundary, one synthetic regression, one cycle note, and dedicated CI. No live activation, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, new dependencies, or trading behavior changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 365 (#772). No merge to main.
