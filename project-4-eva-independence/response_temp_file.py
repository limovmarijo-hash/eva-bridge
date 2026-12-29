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
        original_stat = os.fstat(fd)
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
                except OSError:
                    pass
            elif handle is not None and handle != invalid_handle:
                close_handle(handle)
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
        finally:
            os.close(directory_fd)

    def _publish_windows(self, target: Path):
        if self.path is None:
            raise OSError(errno.EINVAL, "Windows temporary pathname is missing")
        descriptor_stat = os.fstat(self.fd)
        source_stat = os.stat(self.path, follow_symlinks=False)
        if (source_stat.st_dev, source_stat.st_ino) != (
            descriptor_stat.st_dev, descriptor_stat.st_ino
        ):
            raise OSError(errno.ESTALE, "temporary pathname no longer names the open file")
        os.link(self.path, target)
        published_stat = os.stat(target, follow_symlinks=False)
        if (published_stat.st_dev, published_stat.st_ino) != (
            descriptor_stat.st_dev, descriptor_stat.st_ino
        ):
            raise OSError(errno.ESTALE, "published target does not name the open file")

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
            os.close(self.fd)
            self.closed = True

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

        class FileRenameInfoEx(ctypes.Structure):
            _fields_ = [
                ("Flags", wintypes.DWORD),
                ("RootDirectory", wintypes.HANDLE),
                ("FileNameLength", wintypes.DWORD),
                ("FileName", wintypes.WCHAR * (len(str(tombstone)) + 1)),
            ]

        rename_info = FileRenameInfoEx()
        rename_info.Flags = 0
        rename_info.RootDirectory = None
        rename_info.FileNameLength = len(str(tombstone).encode("utf-16-le"))
        rename_info.FileName = str(tombstone)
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
