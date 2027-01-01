# Slobodna Eva — Spiral cycle 363

## Independent validation-boundary gap
Cycle 356 normalized a recovery Git stash-drop process-launch OSError, but the command wrapper also raises RuntimeError when Git starts and exits unsuccessfully. That command-rejection path was not normalized at the same cleanup boundary.

## Isolated correction
- Normalize both OSError and RuntimeError from the single recovery stash-drop command as BridgeError(activation_receipt_stash_failed).
- Keep the already-restored worktree and index intact.
- Retain the recovery stash when cleanup fails; do not retry stash apply/drop during receipt retry.
- Add a synthetic temporary local/bare repository regression for a rejected stash-drop command, including remote-ref, receipt, staged/untracked work, stash retention, and idempotent retry assertions.

## Verification
Dedicated exact-head CI compiles the Project 4 tree and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. This cycle is not verified until all six jobs pass on the final head.

## Scope and safety
One narrow exception boundary, one synthetic regression, one cycle note, and dedicated CI. No live activation, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, new dependencies, or trading behavior changed. Draft/unmerged; stacked directly on Spiral cycle 362 (#768). No merge to main.
