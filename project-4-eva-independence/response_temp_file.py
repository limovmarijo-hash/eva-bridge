"""Race-resistant temporary response publication primitives.

Linux uses O_TMPFILE so no private temporary pathname exists.
Windows creates the file with a DELETE-capable native handle, then removes only
its private directory entry by handle (rename to a tombstone + disposition).
"""
import ctypes
import errno
import os
import sys
import tempfile
import uuid
from pathlib import Path


class ResponseTempFile:
    def __init__(self, fd: int, path: Path | None, platform: str):
        self.fd = fd
        self.path = path
        self.platform = platform
        self.closed = False
        self.published = False

    @classmethod
    def create(cls, parent: Path):
        parent = Path(parent)
        if sys.platform == "linux":
            flag = getattr(os, "O_TMPFILE", None)
            if flag is None:
                raise OSError(errno.ENOTSUP, "O_TMPFILE is unavailable")
            fd = os.open(parent, flag | os.O_RDWR, 0o600)
            return cls(fd, None, "linux")
        if os.name == "nt":
            return cls._create_windows(parent)
        raise OSError(errno.ENOTSUP, f"unsupported response-temp platform: {sys.platform}")

    @classmethod
    def _create_windows(cls, parent: Path):
        import msvcrt
        from ctypes import wintypes

        # mkstemp creates the unique name exclusively. Close its handle before
        # opening a DELETE-capable handle because the CRT handle may not share
        # delete access. Compare file identity across the close/reopen gap; if
        # another writer replaced the path, fail closed without unlinking it.
        fd, raw_path = tempfile.mkstemp(
            prefix=".gpt-response-", suffix=".tmp", dir=parent
        )
        path = Path(raw_path)
        try:
            original_stat = os.fstat(fd)
        except BaseException:
            try:
                os.close(fd)
            except BaseException as close_error:
                # Preserve the original descriptor-inspection failure, but never
                # suppress a process-control signal raised during descriptor close.
                if isinstance(close_error, (KeyboardInterrupt, SystemExit, GeneratorExit)):
                    raise
            raise
        os.close(fd)
        fd = -1

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
            wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
            wintypes.HANDLE,
        ]
        create_file.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [wintypes.HANDLE]
        close_handle.restype = wintypes.BOOL

        generic_read = 0x80000000
        generic_write = 0x40000000
        delete_access = 0x00010000
        share_all = 0x00000001 | 0x00000002 | 0x00000004
        open_existing = 3
        file_attribute_normal = 0x00000080
        invalid_handle = ctypes.c_void_p(-1).value
        handle = None
        cleanup_fd = None
        try:
            handle = create_file(
                str(path), generic_read | generic_write | delete_access,
                share_all, None, open_existing, file_attribute_normal, None,
            )
            if handle == invalid_handle:
                error = ctypes.get_last_error()
                raise OSError(error, ctypes.FormatError(error), str(path))
            raw_handle = handle if isinstance(handle, int) else handle.value
            cleanup_fd = msvcrt.open_osfhandle(raw_handle, os.O_RDWR | os.O_BINARY)
            handle = None  # ownership transferred to cleanup_fd
            reopened_stat = os.fstat(cleanup_fd)
            original_identity = (
                original_stat.st_dev, original_stat.st_ino,
                getattr(original_stat, "st_ctime_ns", None), original_stat.st_size,
            )
            reopened_identity = (
                reopened_stat.st_dev, reopened_stat.st_ino,
                getattr(reopened_stat, "st_ctime_ns", None), reopened_stat.st_size,
            )
            if original_identity != reopened_identity:
                raise OSError(
                    errno.ESTALE,
                    "temporary pathname changed before DELETE handle acquisition",
                    str(path),
                )
            return cls(cleanup_fd, path, "windows")
        except BaseException:
            if cleanup_fd is not None:
                try:
                    os.close(cleanup_fd)
                except BaseException as close_error:
                    # Preserve the original creation/identity failure if closing
                    # the acquired descriptor also fails. Process-control signals
                    # must still escape rather than being suppressed.
                    if isinstance(close_error, (KeyboardInterrupt, SystemExit, GeneratorExit)):
                        raise
            elif handle is not None and handle != invalid_handle:
                try:
                    close_handle(handle)
                except BaseException as close_error:
                    # Preserve the original handle-to-descriptor conversion error.
                    # Process-control signals must still escape.
                    if isinstance(close_error, (KeyboardInterrupt, SystemExit, GeneratorExit)):
                        raise
            # Never unlink the pathname here: if it was replaced, path cleanup
            # would recreate the very race this helper is meant to avoid.
            raise

    def _ensure_open(self):
        if self.closed:
            raise ValueError("response temporary file is closed")

    def write_bytes(self, payload: bytes):
        self._ensure_open()
        if not isinstance(payload, bytes):
            raise TypeError("response payload must be bytes")
        view = memoryview(payload)
        offset = 0
        while offset < len(view):
            written = os.write(self.fd, view[offset:])
            if written <= 0:
                raise OSError(errno.EIO, "short response temporary write")
            offset += written
        os.fsync(self.fd)

    def publish(
        self,
        target: Path,
        expected_directory_identity: tuple[int, int] | None = None,
    ):
        self._ensure_open()
        target = Path(target)
        if self.platform == "linux":
            self._publish_linux(target, expected_directory_identity)
        elif self.platform == "windows":
            self._publish_windows(target, expected_directory_identity)
        else:
            raise OSError(errno.ENOTSUP, "unsupported response-temp platform")
        self.published = True

    def _publish_linux(
        self, target: Path, expected_directory_identity: tuple[int, int] | None
    ):
        directory_fd = os.open(
            target.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
        )
        try:
            directory_stat = os.fstat(directory_fd)
            if expected_directory_identity is not None and (
                directory_stat.st_dev, directory_stat.st_ino
            ) != expected_directory_identity:
                raise OSError(errno.ESTALE, "response inbox directory changed", str(target.parent))
            libc = ctypes.CDLL(None, use_errno=True)
            linkat = libc.linkat
            linkat.argtypes = [
                ctypes.c_int, ctypes.c_char_p,
                ctypes.c_int, ctypes.c_char_p,
                ctypes.c_int,
            ]
            linkat.restype = ctypes.c_int
            source = f"/proc/self/fd/{self.fd}".encode("ascii")
            destination = os.fsencode(target.name)
            result = linkat(-100, source, directory_fd, destination, 0x400)
            if result != 0:
                error = ctypes.get_errno()
                if error == errno.EEXIST:
                    raise FileExistsError(error, os.strerror(error), str(target))
                raise OSError(error, os.strerror(error), str(target))
            # linkat has published the target even if closing directory_fd fails.
            self.published = True
        finally:
            # Match the Windows publication contract: a secondary directory-fd
            # close failure must not mask the primary link/publication failure.
            # Process-control signals raised during close still propagate.
            publication_error_active = sys.exc_info()[0] is not None
            try:
                os.close(directory_fd)
            except BaseException as close_error:
                if not publication_error_active or isinstance(
                    close_error, (KeyboardInterrupt, SystemExit, GeneratorExit)
                ):
                    raise

    @staticmethod
    def _windows_handle_identity(handle):
        from ctypes import wintypes

        class FileTime(ctypes.Structure):
            _fields_ = [
                ("LowDateTime", wintypes.DWORD),
                ("HighDateTime", wintypes.DWORD),
            ]

        class ByHandleFileInformation(ctypes.Structure):
            _fields_ = [
                ("FileAttributes", wintypes.DWORD),
                ("CreationTime", FileTime),
                ("LastAccessTime", FileTime),
                ("LastWriteTime", FileTime),
                ("VolumeSerialNumber", wintypes.DWORD),
                ("FileSizeHigh", wintypes.DWORD),
                ("FileSizeLow", wintypes.DWORD),
                ("NumberOfLinks", wintypes.DWORD),
                ("FileIndexHigh", wintypes.DWORD),
                ("FileIndexLow", wintypes.DWORD),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        get_info = kernel32.GetFileInformationByHandle
        get_info.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(ByHandleFileInformation)
        ]
        get_info.restype = wintypes.BOOL
        info = ByHandleFileInformation()
        if not get_info(handle, ctypes.byref(info)):
            error = ctypes.get_last_error()
            raise OSError(error, ctypes.FormatError(error))
        file_index = (int(info.FileIndexHigh) << 32) | int(info.FileIndexLow)
        return int(info.VolumeSerialNumber), file_index

    def _publish_windows(
        self, target: Path, expected_directory_identity: tuple[int, int] | None
    ):
        import msvcrt
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
            wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
            wintypes.HANDLE,
        ]
        create_file.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [wintypes.HANDLE]
        close_handle.restype = wintypes.BOOL

        directory_handle = create_file(
            str(target.parent),
            0x00000002 | 0x00000080,  # FILE_ADD_FILE | FILE_READ_ATTRIBUTES
            0x00000001 | 0x00000002 | 0x00000004,
            None, 3, 0x02000000, None,  # OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS
        )
        if directory_handle == ctypes.c_void_p(-1).value:
            error = ctypes.get_last_error()
            raise OSError(error, ctypes.FormatError(error), str(target.parent))
        try:
            directory_volume, directory_index = self._windows_handle_identity(directory_handle)
            source_volume, _ = self._windows_handle_identity(msvcrt.get_osfhandle(self.fd))
            if source_volume != directory_volume:
                raise OSError(errno.EXDEV, "response inbox is on a different volume", str(target.parent))
            if (
                expected_directory_identity is not None
                and directory_index != expected_directory_identity[1]
            ):
                raise OSError(errno.ESTALE, "response inbox directory changed", str(target.parent))

            class IoStatusBlock(ctypes.Structure):
                _fields_ = [
                    ("Status", wintypes.LONG),
                    ("Information", ctypes.c_void_p),
                ]

            target_name_utf16 = target.name.encode("utf-16-le")
            target_name_units = len(target_name_utf16) // 2

            class FileLinkInformationEx(ctypes.Structure):
                _fields_ = [
                    ("Flags", wintypes.ULONG),
                    ("RootDirectory", wintypes.HANDLE),
                    ("FileNameLength", wintypes.ULONG),
                    ("FileName", wintypes.WCHAR * (target_name_units + 1)),
                ]

            link_info = FileLinkInformationEx()
            link_info.Flags = 0  # create-if-absent; no replace or POSIX override
            link_info.RootDirectory = directory_handle
            link_info.FileNameLength = len(target_name_utf16)
            link_info.FileName = target.name
            iosb = IoStatusBlock()

            ntdll = ctypes.WinDLL("ntdll")
            nt_set = ntdll.NtSetInformationFile
            nt_set.argtypes = [
                wintypes.HANDLE, ctypes.POINTER(IoStatusBlock), wintypes.LPVOID,
                wintypes.ULONG, wintypes.ULONG,
            ]
            nt_set.restype = wintypes.LONG
            status = int(nt_set(
                msvcrt.get_osfhandle(self.fd),
                ctypes.byref(iosb),
                ctypes.byref(link_info),
                ctypes.sizeof(link_info),
                72,  # FileLinkInformationEx (Windows 10 version 1809+)
            )) & 0xFFFFFFFF
            if status == 0xC0000035:  # STATUS_OBJECT_NAME_COLLISION
                raise FileExistsError(errno.EEXIST, "response target already exists", str(target))
            if status != 0:
                error = errno.EACCES if status in (0xC0000022, 0xC0000056) else errno.EIO
                raise OSError(
                    error,
                    f"NtSetInformationFile(FileLinkInformationEx) failed: NTSTATUS=0x{status:08X}",
                    str(target),
                )
            # Publication is complete before directory-handle cleanup begins.
            self.published = True
        finally:
            # Preserve a publication exception if directory-handle cleanup itself
            # raises; a secondary close failure must not mask the primary cause.
            publication_error_active = sys.exc_info()[0] is not None
            try:
                close_succeeded = close_handle(directory_handle)
            except BaseException as close_error:
                if not publication_error_active or isinstance(
                    close_error, (KeyboardInterrupt, SystemExit, GeneratorExit)
                ):
                    raise
            else:
                if not close_succeeded and not publication_error_active:
                    error = ctypes.get_last_error() or errno.EIO
                    raise OSError(
                        error,
                        "response directory handle close failed after publication",
                        str(target.parent),
                    )

    def cleanup(self) -> bool:
        """Close safely; on Windows remove only the private link by handle.

        False means Windows could not safely identify/clean the private link.
        No path-based unlink fallback is ever attempted.
        """
        if self.closed:
            return False
        try:
            if self.platform == "linux":
                return True
            if self.platform == "windows":
                return self._cleanup_windows()
            return False
        finally:
            # Never retry close after an error: the descriptor may already be closed
            # and its numeric value may be reused by an unrelated file.
            self.closed = True
            os.close(self.fd)

    def _cleanup_windows(self) -> bool:
        import msvcrt
        from ctypes import wintypes

        if self.path is None:
            return False
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        set_information = kernel32.SetFileInformationByHandle
        set_information.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
        ]
        set_information.restype = wintypes.BOOL
        handle = msvcrt.get_osfhandle(self.fd)
        tombstone = self.path.with_name(
            f"{self.path.name}.cleanup-{uuid.uuid4().hex}"
        )

        tombstone_name = str(tombstone)
        tombstone_name_utf16 = tombstone_name.encode("utf-16-le")
        tombstone_name_units = len(tombstone_name_utf16) // 2

        class FileRenameInfoEx(ctypes.Structure):
            _fields_ = [
                ("Flags", wintypes.DWORD),
                ("RootDirectory", wintypes.HANDLE),
                ("FileNameLength", wintypes.DWORD),
                ("FileName", wintypes.WCHAR * (tombstone_name_units + 1)),
            ]

        rename_info = FileRenameInfoEx()
        rename_info.Flags = 0
        rename_info.RootDirectory = None
        rename_info.FileNameLength = len(tombstone_name_utf16)
        rename_info.FileName = tombstone_name
        renamed = set_information(
            handle, 22, ctypes.byref(rename_info), ctypes.sizeof(rename_info)
        )
        if not renamed:
            return False

        class FileDispositionInfoEx(ctypes.Structure):
            _fields_ = [("Flags", wintypes.DWORD)]

        disposition = FileDispositionInfoEx(0x00000001 | 0x00000002)
        deleted = set_information(
            handle, 21, ctypes.byref(disposition), ctypes.sizeof(disposition)
        )
        return bool(deleted)
