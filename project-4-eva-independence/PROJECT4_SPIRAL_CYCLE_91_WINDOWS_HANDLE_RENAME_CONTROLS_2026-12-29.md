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
