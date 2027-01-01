# Slobodna Eva — Spiral cycle 373: normalize recovery rebase timeout

## Finding

After the first receipt push is rejected, the consumer may preserve unrelated staged, unstaged, and untracked work in a recovery stash and run `git pull --rebase` before restoring that work. The refresh boundary normalized process-launch and command-rejection failures but omitted `subprocess.TimeoutExpired`.

A timeout is ambiguous: the rebase may already have completed. The consumer must return the stable refresh error while retaining the recovery stash and local receipt; it must not discard the only recoverable copy of unrelated work.

## Correction

- Normalize `subprocess.TimeoutExpired` at this recovery `git pull --rebase` boundary only.
- Preserve `BridgeError(activation_receipt_refresh_failed)`.
- Add a synthetic local/bare repository regression in which the real rebase completes and the wrapper then reports a timeout.
- Verify the local receipt remains unpublished, all staged/unstaged/untracked payloads remain in the exact new recovery stash, both pre-existing stash identities remain unchanged, and retry publishes the receipt without consuming the recovery stash.

## Verification gate

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark the cycle verified until all six jobs pass on the final head and the cycle-373 regression is visible as passing in the logs.

## Scope and safety

One recovery refresh exception boundary, one focused synthetic regression, one cycle note, and dedicated CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies, or Project 2 behavior changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 372 (#785). No merge to main.
