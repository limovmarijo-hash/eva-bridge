# Slobodna Eva — Spiral cycle 369: reconcile recovery stash-push timeout

## Finding
Cycle 368 covered a late wrapper failure after Git had successfully created a recovery stash, including preservation of two pre-existing stash entries. Static review found that the recovery stash-push boundary still caught `OSError` and `RuntimeError` but not `subprocess.TimeoutExpired`, even though the same `_run` helper can raise a timeout after the underlying Git operation has taken effect.

Without normalizing that ambiguous outcome, the newly created stash could remain retained while the current receipt retry exits before inventory reconciliation and restoration.

## Correction
- Treat `subprocess.TimeoutExpired` like the already-covered ambiguous `OSError`/`RuntimeError` outcomes at this single recovery stash-push boundary.
- Reuse the existing before/after stash inventory reconciliation; proceed only when the newly created recovery stash is observable.
- Preserve the existing fail-closed `BridgeError(activation_receipt_stash_failed)` behavior when stash creation cannot be established.
- Add a synthetic temporary local/bare repository regression where the real stash push succeeds and the wrapper then raises `subprocess.TimeoutExpired`. Verify exact receipt publication, staged/unstaged/untracked work restoration, exactly one recovery stash push, and preservation of both pre-existing stash identities and payloads.

## Verification gate
Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark the cycle verified until all six jobs pass on the final head and the cycle-369 regression is visible as passing in the logs.

## Scope and safety
One exception tuple at one recovery boundary, one focused synthetic regression, one cycle note, and dedicated CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services, new dependencies, or Project 2 trading behavior changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 368 (#779). No merge to main.
