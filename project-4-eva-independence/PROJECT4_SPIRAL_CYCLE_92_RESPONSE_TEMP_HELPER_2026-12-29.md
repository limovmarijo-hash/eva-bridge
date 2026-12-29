# Project 4 — Spiral cycle 92: isolated response temporary-file helper

## Starting evidence

Cycle 89 established that Linux O_TMPFILE publication through /proc/self/fd and linkat(AT_SYMLINK_FOLLOW) works on the tested Linux CI filesystem, with EEXIST preserving an existing destination.

Cycles 90–91 established on the GitHub Windows runner:
- FileRenameInfoEx on a single-link file succeeds.
- With a normal published hard link, FileRenameInfoEx moves only the still-existing private link to a tombstone.
- FileDispositionInfoEx then removes that private tombstone while preserving the published hard link.
- If the private name was already replaced, the handle rename/disposition operations fail closed with ERROR_ACCESS_DENIED, leaving the replacement and published link untouched.

## Cycle 92 isolated helper

Added response_temp_file.py, not yet integrated into the importer.

Linux path:
- creates an unnamed inode with O_TMPFILE in the stable parent directory;
- writes and fsyncs through the open descriptor;
- publishes with linkat using /proc/self/fd and AT_SYMLINK_FOLLOW;
- never creates or removes a private temporary pathname;
- has no named-file fallback if O_TMPFILE/procfs is unsupported.

Windows path:
- creates a unique file with CreateFileW using GENERIC_READ, GENERIC_WRITE and DELETE access, sharing read/write/delete;
- wraps the native handle as a Python file descriptor for writing/fsync;
- publishes with create-if-absent hard-link semantics and checks that source and published target still identify the open file;
- cleanup renames the private link by FileRenameInfoEx to a unique tombstone and removes that tombstone by FileDispositionInfoEx;
- if the private pathname was replaced, cleanup returns false and closes the handle without any path-based unlink fallback.

Added isolated tests for Linux publication/conflict and Windows normal cleanup/replacement preservation. Updated the Windows CI job to run the helper tests explicitly.

## Limits

This helper is experimental. It does not modify import_gpt_responses, the staging runtime, stable activation, or any installer. In particular:
- Windows publication still uses a pathname-based hard-link call bracketed by handle-identity checks; this helper does not claim that all source-path replacement races are solved.
- A failed Windows cleanup can leave an orphan tombstone if the disposition call fails after rename; it never falls back to unsafe unlink.
- Linux O_TMPFILE requires filesystem support and mounted procfs; unsupported environments fail closed.
- The full importer round trip, inbox directory replacement, existing-target conflicts, crash recovery, and Lenovo/Windows 10 local behavior remain to be tested before integration.

Cycle 92 is helper-level test-first work only. Keep cycle-87 regression unchanged. No merge, no new dependencies, no local runtime or stable activation changes, no secrets, paid services or financial activity.

## Exact-head helper results — 2026-12-29

Tested code head: 20eb082dc7ef040a9ec0fd8bbbaa430155f47217. GitHub Actions run [52447122632](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52447122632).

- Linux O_TMPFILE helper tests: 2/2 passed (unnamed publication and no-replace conflict).
- Windows helper tests: 2/2 passed (normal publish/rename/disposition and replaced-name fail-closed preservation).
- Windows native controls: 4/4 passed. Single-link rename works; normal multi-link rename+disposition removes only the private link; replaced-name operations fail closed and preserve the replacement and published link.
- The full Project 4 workflow remains red because the existing production importer regression still fails in test_local_bridge.py. This helper is not yet integrated, so that failure is expected and has not been hidden.
