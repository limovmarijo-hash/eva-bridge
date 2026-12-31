# Project 4 — Spiral cycle 88: design gate for handle-bound temporary-file cleanup

## Confirmed starting point

Cycle 87's exact-head workflow reproduced deletion of a replacement file inserted after cycle 86's device/inode check and immediately before its path-based `os.unlink`. The same assertion failed on Linux/Python 3.11 and Windows. This confirms that a separate path identity check followed by path-based unlink is not safe against a concurrent replacement in that interval.

Cycle 86's check remains useful for the earlier replacement window, but it does not close the stat/unlink race. The cycle-87 regression remains the acceptance test and must not be weakened or deleted.

## Standard-library capability review

The current importer needs a temporary object that can be atomically published under the response receipt name with create-if-absent semantics, then safely cleaned up if publication does not consume it.

Python's `tempfile.TemporaryFile` has materially different platform behavior:
- On Linux, Python may use `O_TMPFILE` (kernel 3.11+), which creates an unnamed temporary inode. This is a promising route, but publication requires a separately verified handle-based link operation; the existing `os.link(path, target)` flow cannot address an unnamed inode.
- On non-POSIX platforms, `TemporaryFile` is an alias for `NamedTemporaryFile`. Windows `O_TEMPORARY` marks a file for deletion on close, but that behavior must not be assumed compatible with publishing a persistent hard link.
- Python documents `os.unlink(..., dir_fd=...)` as Unix-only; a directory descriptor anchors the parent lookup but does not make the leaf unlink conditional on the inode previously inspected. Windows does not support `dir_fd` for these operations.

References:
- Python tempfile documentation: https://docs.python.org/3/library/tempfile.html
- Python os documentation: https://docs.python.org/3/library/os.html

## Candidate directions — not yet accepted

1. **Linux:** prototype an `O_TMPFILE` flow and a handle-based publication operation (likely a small, audited `linkat(AT_EMPTY_PATH)` wrapper). Verify filesystem support and permissions on the actual GitHub runner filesystem. Do not silently fall back to the vulnerable named-path cleanup.
2. **Windows:** investigate a handle-based disposition or rename operation using the already-open file handle. Verify the exact Win32 API semantics, access/share flags, atomic create-if-absent behavior, and cleanup behavior under replacement. Any `ctypes` wrapper requires focused tests and careful handle lifetime management.
3. **Other POSIX platforms:** no equivalent portable implementation is established by this review. A platform without a proven handle-bound primitive must retain an explicitly limited/fail-closed behavior rather than inherit an unsafe fallback.

A simpler policy of leaving an uncertain temporary file behind would avoid deleting another writer's file, but creates orphan accumulation and is not accepted as a final design without bounded lifecycle and privacy analysis.

## Acceptance gate for the next implementation cycle

- Keep the cycle-87 race injection unchanged as a regression.
- Demonstrate that cleanup acts on the exact file object created by the importer, not a later object occupying the same pathname.
- Preserve atomic create-if-absent publication and the existing valid-response round trip.
- Cover Linux and Windows independently; add a platform-specific skip only where the implementation is deliberately unsupported and fails closed.
- Verify normal cleanup, replacement preservation, publication conflict, importer error, and descriptor/handle closure.
- Do not claim a race-free filesystem sandbox; document the precise threat boundary and platform support.
- No new dependencies, secrets, paid services, local installation, configuration changes, stable runtime changes, or main-branch changes.

## Decision

No production correction is selected in cycle 88. The correct next step is a small platform-specific prototype with adversarial tests, not another path-based identity check. Cycle 88 records the design gate only; exact-head CI and runtime behavior are not claimed.

## Follow-up native API review

The native API review makes the candidate paths more concrete, but still does not establish a safe implementation:

- **Linux:** the Linux `open(2)` manual documents `O_TMPFILE` as an unnamed inode that is discarded on last close unless linked, and documents publication with `linkat(fd, "", ..., AT_EMPTY_PATH)`. It also warns that filesystem support is limited and capability requirements apply. This is a plausible way to eliminate the private temporary pathname entirely on supported filesystems. It still needs an exact runner test, no unsafe fallback, and a check that target creation remains no-replace/atomic.
- **Windows:** Microsoft documents `SetFileInformationByHandle` with `FileDispositionInfo` as marking the file referenced by an open handle for deletion; the handle must have the appropriate DELETE access. This is a candidate for cleanup bound to the original file object. Because this importer publishes a hard link before cleanup, the prototype must explicitly test what happens to both hard-link names when disposition is set and the handle closes. Do not assume it removes only the private temporary name or preserves the published receipt.
- **Python portability:** Python documents `dir_fd` support as Unix-only; it is not a Windows solution and does not by itself bind unlink to a previously checked leaf identity.

References:
- Linux `open(2)`: https://man7.org/linux/man-pages/man2/open.2.html
- Linux `link(2)`: https://man7.org/linux/man-pages/man2/link.2.html
- Microsoft `SetFileInformationByHandle`: https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-setfileinformationbyhandle
- Microsoft `FILE_DISPOSITION_INFO`: https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_disposition_info
- Python `os` API: https://docs.python.org/3/library/os.html

The design gate remains open. No prototype, API call, or runtime behavior is claimed as tested in this cycle.
