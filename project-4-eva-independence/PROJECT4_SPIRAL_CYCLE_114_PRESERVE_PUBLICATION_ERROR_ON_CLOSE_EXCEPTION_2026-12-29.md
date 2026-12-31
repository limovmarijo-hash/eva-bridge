# Project 4 — Spiral cycle 114: preserve publication errors when Windows handle close raises

Date: 2026-12-29

## Newly isolated exception boundary

Cycle 113 records publication before directory-handle cleanup and checks a false return from CloseHandle(). Its collision regression also verifies that a false close result does not replace the original FileExistsError.

A distinct exception path remained: if the directory-handle close wrapper raises an exception instead of returning false, Python's finally block can replace an already-active publication exception with that secondary cleanup exception.

## Isolated correction

- Capture whether a publication exception is already active before attempting directory-handle close.
- If close raises without an earlier publication error, propagate the close exception.
- If close raises while publication is already failing, preserve the original publication exception.
- Keep the published state set before cleanup after successful native publication.
- Add Windows-only regressions for a close exception after successful publication and for a close exception during a no-replace collision.
- Verify that successful publication remains present and that a pre-existing collision target remains byte-for-byte unchanged.

No change to the stable Bridge runtime, importer protocol, activation, scheduler, publication naming, no-replace semantics, or local Lenovo installation.

## Verification gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell. Inspect the Windows log to confirm both new regressions execute and pass, and preserve the cycle-105 through cycle-113 publication/cleanup regressions. Verify the staging installer immutable source commit and all three blob pins.

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
