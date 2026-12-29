# Project 4 — Spiral cycle 90: Windows handle-bound rename probe

## Starting evidence

Cycle 87's test-first regression remains unchanged: path-based stat followed by unlink can delete a replacement temporary file. Cycle 89 established:
- Linux O_TMPFILE publication through /proc/self/fd and linkat(AT_SYMLINK_FOLLOW) passed both no-private-path publication and create-if-absent conflict probes.
- Windows SetFileInformationByHandle(FileDispositionInfo) and FileDispositionInfoEx with POSIX semantics both returned ERROR_ACCESS_DENIED (WinError 5) in the published-hard-link/replaced-private-name scenario.

## New candidate

Microsoft documents FileRenameInfoEx as a handle-based rename class. The FILE_RENAME_INFORMATION_EX layout includes flags, a directory handle, a UTF-16 destination name length, and the destination name. Renaming requires DELETE access to the file and suitable access to the destination directory.

Sources:
- https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-fscc/4217551b-d2c0-42cb-9dc1-69a716cf6d0c
- https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntifs/ns-ntifs-_file_rename_information

## Cycle 90 test-first probe

The isolated Windows test:
1. Creates a private temporary file and a published hard link.
2. Opens the original object with DELETE access and share-delete enabled.
3. Removes and replaces the private temporary pathname while the handle remains open.
4. Calls SetFileInformationByHandle(FileRenameInfoEx) to rename the object to a unique tombstone path.
5. Requires both the published original link and the replacement at the old private name to remain intact, and rejects a rename that moves the published link.

The test is exploratory. A failure is evidence that this handle-rename candidate is unsuitable for the current multi-hard-link publication flow; it is not permission to change production cleanup. The cycle-87 regression remains unchanged.

## Boundaries

Test and research only. No production importer, installer, configuration, local runtime, stable ten-minute activation, or main-branch change. No merge, new dependencies, secrets, paid services, financial activity, or local Lenovo changes. Hosted CI does not establish local runtime behavior or a race-free filesystem sandbox.
