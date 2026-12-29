import ctypes
import os
import sys
import tempfile
import unittest
from ctypes import wintypes
from pathlib import Path


STATUS_SUCCESS = 0x00000000
STATUS_OBJECT_NAME_COLLISION = 0xC0000035
STATUS_ACCESS_DENIED = 0xC0000022
STATUS_DELETE_PENDING = 0xC0000056
STATUS_OBJECT_NAME_NOT_FOUND = 0xC0000034


def _windows_api():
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
    return kernel32, create_file, close_handle


def _create_open_file(path: Path, payload: bytes) -> int:
    import msvcrt

    _, create_file, _ = _windows_api()
    handle = create_file(
        str(path),
        0x80000000 | 0x40000000 | 0x00010000,  # GENERIC_READ|WRITE|DELETE
        0x00000001 | 0x00000002 | 0x00000004,  # share read/write/delete
        None, 1, 0x00000080, None,  # CREATE_NEW, FILE_ATTRIBUTE_NORMAL
    )
    if handle == ctypes.c_void_p(-1).value:
        error = ctypes.get_last_error()
        raise OSError(error, ctypes.FormatError(error), str(path))
    raw = handle if isinstance(handle, int) else handle.value
    try:
        fd = msvcrt.open_osfhandle(raw, os.O_RDWR | os.O_BINARY)
    except BaseException:
        _windows_api()[2](handle)
        raise
    os.write(fd, payload)
    os.fsync(fd)
    os.lseek(fd, 0, os.SEEK_SET)
    return fd


def _read_path_with_share_delete(path: Path) -> bytes:
    import msvcrt

    _, create_file, close_handle = _windows_api()
    handle = create_file(
        str(path), 0x80000000,
        0x00000001 | 0x00000002 | 0x00000004,
        None, 3, 0x00000080, None,
    )
    if handle == ctypes.c_void_p(-1).value:
        error = ctypes.get_last_error()
        raise OSError(error, ctypes.FormatError(error), str(path))
    raw = handle if isinstance(handle, int) else handle.value
    try:
        fd = msvcrt.open_osfhandle(raw, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        close_handle(handle)
        raise
    try:
        chunks = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                return b"".join(chunks)
            chunks.append(chunk)
    finally:
        os.close(fd)


def _open_directory_for_links(path: Path):
    _, create_file, _ = _windows_api()
    handle = create_file(
        str(path),
        0x00000002 | 0x00000080 | 0x00010000,  # FILE_ADD_FILE | FILE_READ_ATTRIBUTES | DELETE
        0x00000001 | 0x00000002 | 0x00000004,
        None, 3, 0x02000000, None,  # OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS
    )
    if handle == ctypes.c_void_p(-1).value:
        error = ctypes.get_last_error()
        raise OSError(error, ctypes.FormatError(error), str(path))
    return handle


def _nt_link_by_handle(file_handle, directory_handle, name: str, info_class: int):
    ntdll = ctypes.WinDLL("ntdll")

    class IoStatusBlock(ctypes.Structure):
        _fields_ = [
            ("Status", wintypes.LONG),
            ("Information", ctypes.c_void_p),
        ]

    if info_class == 11:
        class FileLinkInformation(ctypes.Structure):
            _fields_ = [
                ("ReplaceIfExists", wintypes.BOOLEAN),
                ("RootDirectory", wintypes.HANDLE),
                ("FileNameLength", wintypes.ULONG),
                ("FileName", wintypes.WCHAR * (len(name) + 1)),
            ]
        info = FileLinkInformation()
        info.ReplaceIfExists = 0
    elif info_class == 72:
        class FileLinkInformationEx(ctypes.Structure):
            _fields_ = [
                ("Flags", wintypes.ULONG),
                ("RootDirectory", wintypes.HANDLE),
                ("FileNameLength", wintypes.ULONG),
                ("FileName", wintypes.WCHAR * (len(name) + 1)),
            ]
        info = FileLinkInformationEx()
        info.Flags = 0  # create-if-absent; no replace or POSIX override
    else:
        raise ValueError(info_class)

    info.RootDirectory = directory_handle
    info.FileNameLength = len(name.encode("utf-16-le"))
    info.FileName = name
    iosb = IoStatusBlock()
    nt_set = ntdll.NtSetInformationFile
    nt_set.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(IoStatusBlock), wintypes.LPVOID,
        wintypes.ULONG, wintypes.ULONG,
    ]
    nt_set.restype = wintypes.LONG
    status = int(nt_set(
        file_handle, ctypes.byref(iosb), ctypes.byref(info),
        ctypes.sizeof(info), info_class,
    )) & 0xFFFFFFFF
    return status, int(iosb.Status) & 0xFFFFFFFF


@unittest.skipUnless(sys.platform == "win32", "Windows native handle-link probe")
class WindowsNativeHandleLinkProbeTests(unittest.TestCase):
    def _link(self, info_class, *, replace_source=False, target_exists=False):
        import msvcrt

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            source = root / "private.tmp"
            target = inbox / "response.json"
            original = b'{"writer":"original"}'
            replacement = b'{"writer":"replacement"}'
            fd = _create_open_file(source, original)
            directory_handle = _open_directory_for_links(inbox)
            displaced = root / "displaced-original.tmp"
            try:
                if target_exists:
                    target.write_bytes(b"pre-existing-target")
                if replace_source:
                    # Rename the original away while its handle remains open,
                    # then reuse the old source name for a different file.
                    os.replace(source, displaced)
                    source.write_bytes(replacement)

                file_handle = msvcrt.get_osfhandle(fd)
                status, iosb_status = _nt_link_by_handle(
                    file_handle, directory_handle, target.name, info_class
                )

                if target_exists:
                    self.assertEqual(status, STATUS_OBJECT_NAME_COLLISION)
                    self.assertEqual(_read_path_with_share_delete(target), b"pre-existing-target")
                    self.assertEqual(_read_path_with_share_delete(source), original if not replace_source else replacement)
                    if replace_source:
                        self.assertEqual(_read_path_with_share_delete(displaced), original)
                elif replace_source:
                    # Either the native operation can link the still-open
                    # original object, or it must fail closed. It must never
                    # publish the replacement now occupying the old pathname.
                    if status == STATUS_SUCCESS:
                        self.assertEqual(_read_path_with_share_delete(target), original)
                    else:
                        self.assertIn(status, {
                            STATUS_ACCESS_DENIED,
                            STATUS_DELETE_PENDING,
                            STATUS_OBJECT_NAME_NOT_FOUND,
                        })
                        self.assertFalse(target.exists())
                    self.assertEqual(_read_path_with_share_delete(source), replacement)
                    self.assertEqual(_read_path_with_share_delete(displaced), original)
                else:
                    self.assertEqual(status, STATUS_SUCCESS)
                    self.assertEqual(_read_path_with_share_delete(target), original)
                    self.assertEqual(_read_path_with_share_delete(source), original)
                if status == STATUS_SUCCESS:
                    self.assertEqual(iosb_status, STATUS_SUCCESS)
                return status
            finally:
                _windows_api()[2](directory_handle)
                os.close(fd)


    def _link_after_directory_path_replacement(self, info_class):
        import msvcrt

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            displaced = root / "displaced-inbox"
            source = root / "private.tmp"
            original = b'{"writer":"original"}'
            fd = _create_open_file(source, original)
            directory_handle = _open_directory_for_links(inbox)
            try:
                # The open directory handle must keep identifying the original
                # directory even after its pathname is moved and reused.
                os.replace(inbox, displaced)
                inbox.mkdir()
                status, iosb_status = _nt_link_by_handle(
                    msvcrt.get_osfhandle(fd),
                    directory_handle,
                    "response.json",
                    info_class,
                )
                self.assertEqual(status, STATUS_SUCCESS)
                self.assertEqual(iosb_status, STATUS_SUCCESS)
                self.assertEqual(
                    _read_path_with_share_delete(displaced / "response.json"),
                    original,
                )
                self.assertFalse((inbox / "response.json").exists())
                self.assertEqual(_read_path_with_share_delete(source), original)
            finally:
                _windows_api()[2](directory_handle)
                os.close(fd)

    def test_file_link_information_ex_binds_original_directory_handle(self):
        self._link_after_directory_path_replacement(72)

    def test_file_link_information_legacy_binds_original_directory_handle(self):
        self._link_after_directory_path_replacement(11)

    def test_file_link_information_ex_publishes_by_handle(self):
        self._link(72)

    def test_file_link_information_legacy_publishes_by_handle(self):
        self._link(11)

    def test_file_link_information_ex_never_overwrites_existing_target(self):
        self._link(72, target_exists=True)

    def test_file_link_information_legacy_never_overwrites_existing_target(self):
        self._link(11, target_exists=True)

    def test_file_link_information_ex_does_not_publish_replaced_source_path(self):
        self._link(72, replace_source=True)

    def test_file_link_information_legacy_does_not_publish_replaced_source_path(self):
        self._link(11, replace_source=True)


if __name__ == "__main__":
    unittest.main()
