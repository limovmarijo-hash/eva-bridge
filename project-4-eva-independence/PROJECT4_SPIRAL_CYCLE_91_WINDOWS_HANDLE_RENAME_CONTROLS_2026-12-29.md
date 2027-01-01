# Project 4 — Spiral cycle 91: Windows handle-rename controls

## Starting evidence

Cycle 89 showed that FileDispositionInfo and FileDispositionInfoEx returned ERROR_ACCESS_DENIED (WinError 5) after the private name was replaced and only the published hard link remained.

Cycle 90 showed that FileRenameInfoEx also returned ERROR_ACCESS_DENIED (WinError 5) in that replaced-name/multi-link state. It was not yet clear whether this was caused by the API/structure setup generally, or specifically by the replaced-name and hard-link state.

## Cycle 91 control experiment

Adds two Windows-only tests:
1. A single-link control that opens a named temporary file with DELETE access and renames it through FileRenameInfoEx. This validates the structure layout and basic API path independently of hard links.
2. A normal multi-link path that creates a published hard link, renames the still-existing private name by handle to a tombstone, then attempts FileDispositionInfoEx on the same handle. It requires the published hard link to survive and the private tombstone to disappear.

These controls distinguish:
- API/structure/access setup errors;
- normal handle rename behavior with multiple hard links;
- deletion behavior after a successful handle rename;
- the separate race case where the private name has already been replaced.

No production code is changed. The cycle-87 regression remains unchanged. A passing control is not production acceptance; the replacement-race test must also remain safe, and the complete importer flow must be tested before integration.

## Boundaries

Research and test only. No production importer, installer, configuration, local runtime, stable ten-minute activation, or main-branch change. No merge, new dependencies, secrets, paid services, financial activity, or local Lenovo changes.

## Exact-head results — 2026-12-29

Code/test head: 0211c4f4cf406e90e7174d860186e286ddb965d8. GitHub Actions run [52446714852](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52446714852).

- Windows single-link FileRenameInfoEx control: passed.
- Windows normal multi-link sequence: FileRenameInfoEx renamed the still-existing private link to the tombstone; FileDispositionInfoEx then removed that tombstone while the published hard link remained intact. The test passed.
- Windows replaced-private-name scenario from cycle 90: FileRenameInfoEx and both disposition classes still failed closed with ERROR_ACCESS_DENIED (WinError 5), leaving the replacement and published link untouched.
- Linux O_TMPFILE probes passed in the corresponding platform test run.
- Overall Project 4 CI remains red only because the inherited cycle-87 production importer still uses the vulnerable stat/unlink cleanup path. The regression has not been weakened or removed.

Decision: a Windows handle-bound rename followed by FileDispositionInfoEx is a viable candidate for the normal cleanup path. If the private path was replaced first, the operation must fail closed without falling back to path-based unlink. The next cycle should build an isolated, tested cross-platform temporary-object helper (Linux unnamed O_TMPFILE; Windows create/open-by-handle, rename private link to tombstone, then disposition) before wiring it into the production importer.
