# Project 4 — Spiral cycle 93: importer integration of race-resistant temporary files

## Implementation

Relay.import_gpt_responses now uses the cycle-92 ResponseTempFile helper.

Linux:
- Creates an unnamed inode with O_TMPFILE in the stable parent directory.
- Writes and fsyncs through a duplicate descriptor while retaining the publication descriptor.
- Publishes with linkat through /proc/self/fd and AT_SYMLINK_FOLLOW.
- Closes the descriptor after publication; no private temporary pathname is created or unlinked.

Windows:
- Creates a unique temporary name with tempfile.mkstemp, captures its file identity, closes the CRT handle, and reopens it with CreateFileW using GENERIC_READ, GENERIC_WRITE and DELETE access with read/write/delete sharing.
- Compares the reopened handle identity with the original descriptor identity; mismatch fails closed.
- Publishes the hard link after source identity checks and verifies the published target identity.
- Removes the private link by FileRenameInfoEx to a unique tombstone followed by FileDispositionInfoEx.
- If the private path is replaced, cleanup returns false, logs a deferred-cleanup warning, closes handles, and never falls back to path-based unlink. The already-published receipt remains intact.

The staging installer was updated to pin the additional response_temp_file.py source and an immutable reviewed development commit. This changes only the staging installer in this Draft branch; no local install or stable runtime update was performed.

## Regression/test changes

- The cycle-87 replacement-during-cleanup regression is retained and now exercises the handle-bound cleanup path.
- Windows tests inject replacement immediately before handle cleanup and verify the replacement remains untouched while the published receipt remains.
- Linux gets an importer-level regression proving no private temporary pathname is created and the receipt is published.
- Platform-specific path-based tests remain Windows-only where applicable; Linux uses O_TMPFILE helper/importer tests.
- Existing response correlation, hash validation, inbox conflict, symlink, parent-identity, and staging-installer checks remain in the suite.

## Exact-head verification — 2026-12-29

Code/test head: 312fa464aa5f83fffe406c5db33c73b854dbd729. GitHub Actions run [52448007968](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52448007968).

- All six required CI jobs passed: Python 3.10, 3.11, 3.12, 3.13, 3.14, and Windows.
- Linux suite: 379 tests passed on each Python version, including the unnamed-temp importer integration and existing response-import regressions.
- Windows job: all test groups passed, including 90 local-bridge tests and the handle-bound replacement regressions.
- Staging installer integrity test passed with the additional helper source pin.
- The injected Windows replacement cases emitted the expected gpt_response_temp_cleanup_deferred warning; the replacement file and published receipt remained intact.

## Remaining limitation — do not overclaim

Windows hard-link publication still uses os.link with pre/post file-identity checks. The cleanup race is now addressed, but a narrow source-path replacement window around the hard-link publication call is not yet proven impossible. A mismatch is detected after publication and rejected, but the untrusted target artifact is not removed by pathname. Investigate handle-based hard-link creation before calling the Windows publication path fully race-free.

This PR remains Draft. No merge to main, no local Lenovo install, no stable activation changes, no production secrets, paid services, financial activity, or new external dependencies.
