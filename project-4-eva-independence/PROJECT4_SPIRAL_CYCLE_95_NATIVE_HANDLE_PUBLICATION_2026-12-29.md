# Project 4 — Spiral cycle 95: native handle-based publication

## Objective

Remove the remaining Windows source-path race in Relay.import_gpt_responses. Cycle 93 had fixed cleanup by handle but still published with os.link(source_path, target_path). Cycle 94 proved that NtSetInformationFile with FileLinkInformationEx (class 72) can create a hard link from an open file handle and fails closed if the source pathname has been replaced.

## Implementation in this Draft branch

Windows:
- Opens the destination inbox directory with FILE_ADD_FILE and FILE_READ_ATTRIBUTES, sharing read/write/delete.
- Reads the directory's native (VolumeSerialNumber, FileIndex) through GetFileInformationByHandle.
- Compares FileIndex with the captured Python inbox st_ino, and compares the directory volume serial with the source file handle's volume serial. Python st_dev is not treated as the volume serial.
- Calls ntdll!NtSetInformationFile using FileLinkInformationEx (class 72), Flags=0, RootDirectory=the opened inbox directory handle, and a relative destination filename.
- STATUS_OBJECT_NAME_COLLISION maps to FileExistsError; other non-success statuses fail closed. There is no path-based os.link fallback.
- Existing cleanup remains handle-bound: FileRenameInfoEx to a private tombstone, then FileDispositionInfoEx.

Linux:
- Continues to create O_TMPFILE and publish with linkat through /proc/self/fd.
- Opens the destination directory and compares fstat(dirfd) to the captured inbox identity before linking.

Importer:
- Passes the captured inbox identity into ResponseTempFile.publish.
- Removes the now-unnecessary source pathname identity check; the Windows publication operation addresses the already-open file object directly.
- Post-publication target and inbox identity checks remain.

Tests:
- Helper-level tests cover no-replace conflicts, source-path replacement, and inbox-directory replacement on both platforms where applicable.
- Importer tests inject target conflicts and parent swaps through the publication seam rather than patching os.link.
- The cycle-87 replacement-during-cleanup regression remains preserved.

## Supporting Windows probe

Cycle 94 PR #174 and run [52448621383](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52448621383) tested both class 11 and class 72:
- Normal handle link: STATUS_SUCCESS, link count 2.
- Existing target: STATUS_OBJECT_NAME_COLLISION, existing target unchanged.
- Replaced source pathname: STATUS_ACCESS_DENIED, no target created, replacement untouched.
- Native directory FileIndex matched Python st_ino; VolumeSerialNumber was distinct from Python st_dev.

## Limits

NtSetInformationFile is a native NT API, not the public SetFileInformationByHandle interface. Microsoft documentation for these structures/classes is primarily driver/DDI documentation; GitHub Windows runner behavior is verified, but the user's Windows 10 Home build 19045 and local NTFS behavior have not been tested. The staging installer pin must be kept synchronized with the exact helper/importer source commit. No local install or stable runtime update is authorized or performed.

This branch remains Draft pending exact-head CI and review. No merge to main, no local Lenovo changes, no stable activation changes, no secrets, paid services, financial activity, or new external dependencies.

## Exact-head verification — 2026-12-29

Code/test head: d6ac7f63fbcb9a6cb5852b97d9de187af41159f9. GitHub Actions run [52449559947](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52449559947).

- All six required CI jobs passed: Python 3.10, 3.11, 3.12, 3.13, 3.14, and Windows.
- Each Linux Python version passed all 381 tests.
- Windows job passed every group, including 90 local-bridge tests and the response-temp helper regressions.
- The staging-installer integrity test passed with the helper and importer pinned to immutable source commit 8223158b58ed181493ebd11c3552a9b259f99206.
- The cycle-87 temporary-path replacement regressions were restored and passed; the published-leaf replacement regression also remains present.
- The Windows source-path replacement-before-publication test confirms the helper fails closed and leaves the replacement untouched.
- The inbox-directory replacement test passes on Linux and Windows.

The code remains Draft. No local Windows 10 machine test has been performed; GitHub's Windows runner is the only Windows environment verified.
