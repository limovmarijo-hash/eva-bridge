# Project 4 — Spiral cycle 139: Windows process-control exceptions during post-publication close

## Independent boundary
Cycles 137–138 cover a native directory-handle close that reports failure after successful publication: a nonzero last-error, then a zero last-error fallback. Existing tests also cover a KeyboardInterrupt during close while publication itself is failing. The remaining distinct boundary is a process-control exception raised by the close wrapper after the target has already been published successfully.

## Isolated regression
- Publish the target successfully using a real same-directory hard link.
- Exercise KeyboardInterrupt, SystemExit, and GeneratorExit independently while the directory-handle close wrapper raises after successfully releasing its native handle.
- Require the original process-control exception to propagate.
- Require exactly one production close attempt, retained publication state, and byte-identical target contents.
- Verify that normal cleanup removes only the private temporary link and leaves the published target intact.

Windows-only test addition; no production code changes. No merge to main, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, live trading, or new dependencies. Draft only.

## Verification gate
Require exact-head Python 3.10–3.14 and Windows CI. The Windows job must execute this specific regression; the existing failed-publication interrupt test and cycles 137–138 remain separate evidence.
