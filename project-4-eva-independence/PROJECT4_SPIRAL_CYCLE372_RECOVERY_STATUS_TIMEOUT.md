# Slobodna Eva — Spiral cycle 372: normalize recovery status timeout

## Finding

After the first receipt push is rejected, the consumer reads the complete local worktree/index status before deciding whether a recovery stash is needed. This is a read-only preflight. Its handler normalized process-launch and command-rejection failures but omitted subprocess.TimeoutExpired.

If the status command times out, the consumer cannot safely determine whether unrelated staged, unstaged, or untracked work exists. It must fail closed before creating a recovery stash, preserving the local receipt and all user work for retry.

## Correction

- Add subprocess.TimeoutExpired to this status-preflight exception tuple only.
- Preserve the existing BridgeError(activation_receipt_stash_failed) contract.
- Add a synthetic local/bare repository regression with two unrelated pre-existing stashes and staged, unstaged, and untracked work.
- Inject a timeout at the status read after a rejected receipt push; verify no recovery stash is created, worktree/index status and stash identities remain unchanged, the receipt remains local/unpublished, and retry publishes it once without disturbing local work.

## Verification gate

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark the cycle verified until all six jobs pass on the final head and the cycle-372 regression is visible as passing in the logs.

## Scope and safety

One exception tuple at one read-only recovery preflight, one focused synthetic regression, one cycle note, and dedicated CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies, or Project 2 trading behavior changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 371 (#782). No merge to main.
