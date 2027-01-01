# Project 4 — Spiral cycle 138: Windows CloseHandle FALSE with zero last-error

## Independent boundary
Cycle 137 verifies the post-publication CloseHandle(FALSE) path when Windows supplies a nonzero last-error value. The production code also has a deliberate fallback to errno.EIO when the API reports FALSE but the thread-local last-error slot is zero. That fallback branch lacked a direct regression.

## Isolated regression
- Publish the target successfully using a real same-directory hard link.
- Simulate CloseHandle returning FALSE while explicitly setting last-error to zero.
- Require the surfaced OSError to use errno.EIO.
- Require exactly one production close attempt, retained published state, and byte-identical target contents.
- Release the deliberately retained test-owned native handle exactly once outside the production path.

Windows-only test addition; no production code changes. No merge to main, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, live trading, or new dependencies. Draft only.

## Verification gate
Require exact-head Python 3.10–3.14 and Windows CI. The Windows job must execute this specific regression; keep cycle 137's nonzero-last-error test as separate evidence.
