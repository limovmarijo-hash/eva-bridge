# Project 4 — Spiral cycle 89: native temporary-object probes

## Starting evidence

Cycle 87's unchanged regression reproduced deletion of a replacement file in the gap between path identity inspection and path-based unlink on Linux and Windows. Cycle 88 rejected another path-based check as a fix and left the design gate open.

The current importer still uses a named mkstemp object, hard-links it to the response receipt path, then attempts a separate stat followed by unlink for cleanup. The remaining race is specifically the cleanup of that private name.

## Native API findings

### Linux

The Linux man-pages document O_TMPFILE as creating an unnamed inode that is discarded when its final descriptor closes unless it is linked into the filesystem. This removes the private temporary pathname and therefore removes the private-name replacement/cleanup race from this part of the flow.

The direct linkat(fd, "", ..., AT_EMPTY_PATH) route requires CAP_DAC_READ_SEARCH. The documented alternative uses /proc/self/fd/<fd> with AT_SYMLINK_FOLLOW, provided procfs is mounted. The prototype therefore tests the procfs route and does not silently fall back to a named temporary file.

Sources:
- https://www.man7.org/linux/man-pages/man2/openat.2.html
- https://man7.org/linux/man-pages/man2/linkat.2.html

### Windows

Microsoft documents SetFileInformationByHandle(FileDispositionInfo) as a handle-bound delete request and requires DELETE access on the handle. The documentation does not, by itself, establish whether this is safe when the file has already been published as a second hard-link name.

The Windows probe therefore creates a hard link, replaces the private temporary pathname while retaining the original file handle, applies FileDispositionInfo, and verifies both that the published receipt link survives and that the replacement remains untouched. A failed assertion is a useful rejection of this candidate, not a production regression.

Sources:
- https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-setfileinformationbyhandle
- https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_disposition_info

## Cycle 89 experiment

Added only an isolated test module:
- Linux: unnamed O_TMPFILE publication through /proc/self/fd and linkat(AT_SYMLINK_FOLLOW).
- Linux: create-if-absent conflict must return EEXIST and preserve the pre-existing target.
- Windows: handle-disposition behavior under a replaced private name and an existing published hard link.

No production importer, installer, configuration, local runtime, stable activation, or main branch changes are included. No fallback to vulnerable path cleanup is introduced.

## Acceptance and interpretation

- Keep the cycle-87 regression unchanged.
- Treat Linux and Windows results independently.
- If Linux filesystem/procfs/capability support is absent, record unsupported and fail closed; do not silently use mkstemp cleanup as an equivalent.
- If Windows handle disposition removes the published hard link or cannot preserve the replacement, reject it as a cleanup candidate.
- Passing a probe is not yet permission to integrate it into the importer. A follow-up must test normal publication, collision, importer errors, descriptor/handle closure, and the complete response round trip.
- Hosted CI does not establish Lenovo runtime behavior or a race-free filesystem sandbox.

Cycle 89 is exploratory and remains Draft. No merge, no local install, no secrets, paid services, new dependencies, or financial activity.

## Exact-head probe results — 2026-12-29

Code/test head: 5e566ba25fd72f7ca6d904b00da1050b456e2731. GitHub Actions run [52446042062](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52446042062).

- Linux/Python 3.13: both O_TMPFILE probes passed. The unnamed inode was published through /proc/self/fd, survived closing its original descriptor, and a pre-existing destination was preserved with EEXIST. The same two probes also passed in an independent Linux sandbox run.
- Windows: both legacy FileDispositionInfo and FileDispositionInfoEx with POSIX semantics returned ERROR_ACCESS_DENIED (WinError 5) in the hard-link/replaced-private-name scenario. The API did not reach the post-disposition preservation assertions. Reject this direct handle-disposition candidate for the current hard-link publication flow; do not broaden access rights or weaken the test merely to force a pass.
- The full Project 4 workflow remains red because the inherited cycle-87 stat/unlink race regression still fails on Linux and Windows. This is the known test-first finding, not a failure of the Linux unnamed-file probes. Other matrix jobs were cancelled after the first failure.

## Next research direction

Investigate a Windows handle-bound rename/unlink design that identifies the specific directory entry to remove without deleting the published hard-link name, or redesign publication so no second private pathname remains to clean up. Test the exact native operation under replacement before considering production integration. Keep the cycle-87 regression unchanged.
