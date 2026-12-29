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
        0x00000002 | 0x00000080,  # FILE_ADD_FILE | FILE_READ_ATTRIBUTES
        0x00000001 | 0x00000002 | 0x00000004,
        None, 3, 0x02000000, None,  # OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS
    )
    if handle == ctypes.c_void_p(-1).value:
        error = ctypes.get_last_error()
        raise OSError(error, ctypes.FormatError(error), str(path))
    return handle


def _get_handle_identity(file_handle):
    class FileTime(ctypes.Structure):
        _fields_ = [("LowDateTime", wintypes.DWORD), ("HighDateTime", wintypes.DWORD)]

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
    get_info.argtypes = [wintypes.HANDLE, ctypes.POINTER(ByHandleFileInformation)]
    get_info.restype = wintypes.BOOL
    info = ByHandleFileInformation()
    if not get_info(file_handle, ctypes.byref(info)):
        error = ctypes.get_last_error()
        raise OSError(error, ctypes.FormatError(error))
    file_index = (int(info.FileIndexHigh) << 32) | int(info.FileIndexLow)
    return int(info.VolumeSerialNumber), file_index


def _get_link_count(file_handle) -> int:
    class FileTime(ctypes.Structure):
        _fields_ = [("LowDateTime", wintypes.DWORD), ("HighDateTime", wintypes.DWORD)]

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
    get_info.argtypes = [wintypes.HANDLE, ctypes.POINTER(ByHandleFileInformation)]
    get_info.restype = wintypes.BOOL
    info = ByHandleFileInformation()
    if not get_info(file_handle, ctypes.byref(info)):
        error = ctypes.get_last_error()
        raise OSError(error, ctypes.FormatError(error))
    return int(info.NumberOfLinks)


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
            directory_handle_identity = _get_handle_identity(directory_handle)
            directory_path_stat = os.stat(inbox)
            print(
                f"NT_DIR_ID handle={directory_handle_identity} "
                f"path=({directory_path_stat.st_dev},{directory_path_stat.st_ino})"
            )
            try:
                if target_exists:
                    target.write_bytes(b"pre-existing-target")
                if replace_source:
                    os.unlink(source)
                    source.write_bytes(replacement)

                file_handle = msvcrt.get_osfhandle(fd)
                status, iosb_status = _nt_link_by_handle(
                    file_handle, directory_handle, target.name, info_class
                )
                link_count = _get_link_count(file_handle)
                print(
                    f"NT_LINK_PROBE class={info_class} replaced={replace_source} "
                    f"target_exists={target_exists} status=0x{status:08X} "
                    f"iosb=0x{iosb_status:08X} links={link_count}"
                )

                if target_exists:
                    self.assertEqual(status, STATUS_OBJECT_NAME_COLLISION)
                    self.assertEqual(_read_path_with_share_delete(target), b"pre-existing-target")
                    self.assertEqual(_read_path_with_share_delete(source), original if not replace_source else replacement)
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
                    self.assertEqual(source.read_bytes(), replacement)
                else:
                    self.assertEqual(status, STATUS_SUCCESS)
                    self.assertEqual(target.read_bytes(), original)
                    self.assertEqual(_read_path_with_share_delete(source), original)
                if status == STATUS_SUCCESS:
                    self.assertEqual(iosb_status, STATUS_SUCCESS)
                return status
            finally:
                _windows_api()[2](directory_handle)
                os.close(fd)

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
