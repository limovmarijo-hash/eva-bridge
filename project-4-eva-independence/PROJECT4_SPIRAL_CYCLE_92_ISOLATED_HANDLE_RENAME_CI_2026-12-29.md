# Project 4 — Spiral cycle 92: isolate verified native publication probes

Date: 2026-12-29

## Evidence carried forward

- Cycle 89's Linux `O_TMPFILE` publication and no-replace conflict probes passed on Linux.
- Cycle 90 rejected Windows handle-bound rename after the private pathname had already been replaced: both `FileRenameInfo` (class 3) and `FileRenameInfoEx` (class 22) returned WinError 5. The handle-disposition candidate also returned WinError 5. These are rejected experiments, not production regressions.
- Cycle 91's distinct direct handle-rename publication probe passed on Windows for both information classes: no-replace collision preserved the pre-existing destination and source; after removing the destination, the completed source was published and its old temporary pathname disappeared.
- The full Project 4 workflow remained red for two distinct reasons: rejected cycle-90 exploratory methods still execute as ordinary failing tests, and the unchanged cycle-87 regression continues to reproduce the known path-based cleanup race on Linux and Windows.

## Cycle 92 change

Add a separate, narrowly scoped CI workflow. It runs only the positive native candidates:
- Linux: the two existing `O_TMPFILE` publication/no-replace probes.
- Windows: only the cycle-91 direct handle-rename publication test, covering both rename information classes.

The workflow intentionally does not run the rejected cycle-90 experiments or the known-failing cycle-87 regression. Neither is deleted, weakened, or rewritten. The existing full Project 4 workflow remains an honest signal that the broader unresolved regression is still present.

## Acceptance gate

Require both isolated jobs to pass on the exact cycle-92 head. This validates only the native prototype paths in hosted CI. It does not prove a race-free filesystem sandbox, importer integration, Lenovo behavior, stable Bridge runtime, or ten-minute ChatGPT activation.

A passing isolated probe is not permission to integrate the primitive into production. Further work must separately cover normal importer publication, collision, handle closure, failure recovery, and complete response round-trip behavior.

## Safety boundary

Workflow and evidence note only. No production importer, installer, configuration, local runtime, stable activation, or `main` changes. No secrets, paid services, new dependencies, or financial activity. Draft only; no merge.
