# Project 4 — Spiral cycle 113: preserve Windows publication state after directory-handle close failure

Date: 2026-12-29

## Newly isolated Windows boundary

Cycle 112 fixed the Linux case where `linkat()` creates the public response and closing the opened inbox directory descriptor then raises. The Windows handle-bound publication path has the analogous post-publication cleanup boundary: `NtSetInformationFile(FileLinkInformationEx)` can succeed before the directory handle is closed with `CloseHandle()`.

Previously, the Windows helper ignored the Boolean result from `CloseHandle()` and only set `published = True` after the helper returned. A reported directory-handle close failure could therefore be silently ignored, and the publication state was not recorded at the successful native link boundary.

## Isolated correction

- Set `published = True` immediately after successful `NtSetInformationFile(FileLinkInformationEx)`, before directory-handle cleanup.
- Check the `CloseHandle()` result.
- If close reports failure after successful publication and no earlier exception is active, propagate an `OSError` while retaining `published = True`.
- Preserve an earlier publication exception rather than replacing it with a secondary close failure.
- Add a Windows-only regression using the real handle-bound publication path; the close wrapper performs the real close and then reports failure. Require the target payload to exist, state to remain published, the close attempt to occur once, and private-link cleanup to leave the public target intact.

No change to the stable Bridge runtime, importer protocol, activation, scheduler, publication naming, no-replace semantics, or local Lenovo installation.

## Verification gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell. Inspect the Windows log to confirm the new regression executes and passes, and preserve the cycle-105 through cycle-112 publication/cleanup regressions. Recheck staging installer source commit and blob pins.

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
