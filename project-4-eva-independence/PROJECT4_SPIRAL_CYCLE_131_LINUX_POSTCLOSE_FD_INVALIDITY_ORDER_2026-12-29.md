# Project 4 — Spiral cycle 131: verify descriptor invalidity before descriptor-number reuse

## Finding
Cycle 130's Linux post-close regression correctly closes the real temporary descriptor and then checks that its numeric descriptor is invalid. However, the test first reads the published target. That file open may reuse the just-closed descriptor number, making the later `os.fstat()` assertion sensitive to unrelated descriptor allocation.

## Isolated test correction
- Move the `os.fstat(closed_fd)` invalidity assertion immediately after the close-and-exception path.
- Perform no intervening file open before checking invalidity.
- Read and compare the published target bytes afterward, preserving the byte-identical publication assertion.
- Keep the three explicit process-control exception cases, exactly-one-close assertion, closed-state bookkeeping, and idempotent cleanup assertion unchanged.

## Scope and verification
Test-only ordering correction; no production code changes. The test remains Linux-only because it uses `O_TMPFILE`. The existing Project 4 portable-core workflow should run the full suite across Python 3.10–3.14 and Windows; exact-head results will be reported only after they complete.

Draft only; no merge to `main`, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, or new dependencies.
