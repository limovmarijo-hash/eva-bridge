"""Experimental native probes for handle-bound response-temp cleanup.

These tests deliberately do not change or integrate the production importer.
They establish whether platform primitives can avoid a private temporary
pathname, and whether Windows handle disposition preserves a published
hard-link name when the original temporary name is replaced.
"""
import ctypes
import os
import sys
import tempfile
import unittest
from ctypes import wintypes


class LinuxUnnamedTemporaryFileProbeTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE probe")
    def test_unnamed_temp_file_publishes_without_private_path(self):
        tmpfile_flag = getattr(os, "O_TMPFILE", None)
        self.assertIsNotNone(tmpfile_flag, "Python/Linux must expose O_TMPFILE")

        with tempfile.TemporaryDirectory() as directory:
            target_name = b"response.json"
            target_path = os.path.join(directory, target_name.decode("ascii"))
            directory_fd = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            file_fd = -1
            try:
                file_fd = os.open(directory, tmpfile_flag | os.O_RDWR, 0o600)
                payload = b'{"probe":"unnamed inode"}\n'
                self.assertEqual(os.write(file_fd, payload), len(payload))
                os.fsync(file_fd)

                libc = ctypes.CDLL(None, use_errno=True)
                linkat = libc.linkat
                linkat.argtypes = [
                    ctypes.c_int, ctypes.c_char_p,
                    ctypes.c_int, ctypes.c_char_p,
                    ctypes.c_int,
                ]
                linkat.restype = ctypes.c_int
                proc_fd_path = f"/proc/self/fd/{file_fd}".encode("ascii")
                at_symlink_follow = 0x400
                result = linkat(
                    -100, proc_fd_path, directory_fd, target_name,
                    at_symlink_follow,
                )
                if result != 0:
                    error = ctypes.get_errno()
                    self.fail(
                        "O_TMPFILE linkat(/proc/self/fd, AT_SYMLINK_FOLLOW) "
                        f"failed with errno={error}: {os.strerror(error)}"
                    )

                self.assertEqual(os.listdir(directory), ["response.json"])
                with open(target_path, "rb") as published:
                    self.assertEqual(published.read(), payload)
            finally:
                if file_fd >= 0:
                    os.close(file_fd)
                os.close(directory_fd)

            # The published name survives closing the original anonymous handle.
            self.assertTrue(os.path.isfile(target_path))
            with open(target_path, "rb") as published:
                self.assertEqual(published.read(), b'{"probe":"unnamed inode"}\n')

    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE probe")
    def test_unnamed_temp_publication_conflict_is_no_replace(self):
        tmpfile_flag = getattr(os, "O_TMPFILE", None)
        self.assertIsNotNone(tmpfile_flag, "Python/Linux must expose O_TMPFILE")

        with tempfile.TemporaryDirectory() as directory:
            target_path = os.path.join(directory, "response.json")
            with open(target_path, "wb") as existing:
                existing.write(b'{"writer":"pre-existing"}')
            directory_fd = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            file_fd = -1
            try:
                file_fd = os.open(directory, tmpfile_flag | os.O_RDWR, 0o600)
                os.write(file_fd, b'{"writer":"anonymous"}')
                libc = ctypes.CDLL(None, use_errno=True)
                linkat = libc.linkat
                linkat.argtypes = [
                    ctypes.c_int, ctypes.c_char_p,
                    ctypes.c_int, ctypes.c_char_p,
                    ctypes.c_int,
                ]
                linkat.restype = ctypes.c_int
                result = linkat(
                    -100, f"/proc/self/fd/{file_fd}".encode("ascii"),
                    directory_fd, b"response.json", 0x400,
                )
                self.assertEqual(result, -1, "publication must not replace an existing target")
                self.assertEqual(ctypes.get_errno(), 17, "expected EEXIST")
            finally:
                if file_fd >= 0:
                    os.close(file_fd)
                os.close(directory_fd)
            with open(target_path, "rb") as existing:
                self.assertEqual(existing.read(), b'{"writer":"pre-existing"}')


class WindowsHandleDispositionProbeTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "Windows handle-disposition probe")
    def test_handle_disposition_does_not_remove_published_hardlink_or_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary_path = os.path.join(directory, "private.tmp")
            published_path = os.path.join(directory, "response.json")
            with open(temporary_path, "wb") as stream:
                stream.write(b'{"writer":"original"}')
            os.link(temporary_path, published_path)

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
            set_file_information = kernel32.SetFileInformationByHandle
            set_file_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            set_file_information.restype = wintypes.BOOL

            delete_access = 0x00010000
            share_all = 0x00000001 | 0x00000002 | 0x00000004
            open_existing = 3
            file_attribute_normal = 0x00000080
            invalid_handle = ctypes.c_void_p(-1).value
            handle = create_file(
                temporary_path, delete_access, share_all, None,
                open_existing, file_attribute_normal, None,
            )
            self.assertNotEqual(handle, invalid_handle, f"CreateFileW failed: {ctypes.get_last_error()}")

            try:
                # The opened object now has a second name. Replace only the private
                # pathname while retaining the original object through its handle.
                os.unlink(temporary_path)
                with open(temporary_path, "wb") as replacement:
                    replacement.write(b'{"writer":"replacement"}')

                class FileDispositionInfo(ctypes.Structure):
                    _fields_ = [("DeleteFile", wintypes.BOOLEAN)]

                disposition = FileDispositionInfo(True)
                succeeded = set_file_information(
                    handle, 4, ctypes.byref(disposition), ctypes.sizeof(disposition),
                )
                basic_error = 0 if succeeded else ctypes.get_last_error()
                if not succeeded:
                    # Windows 10+ exposes POSIX-style unlink semantics through
                    # FileDispositionInfoEx. Probe it separately; do not infer
                    # safety from the legacy disposition class.
                    class FileDispositionInfoEx(ctypes.Structure):
                        _fields_ = [("Flags", wintypes.DWORD)]

                    disposition_ex = FileDispositionInfoEx(0x00000001 | 0x00000002)
                    succeeded = set_file_information(
                        handle, 21, ctypes.byref(disposition_ex),
                        ctypes.sizeof(disposition_ex),
                    )
                ex_error = 0 if succeeded else ctypes.get_last_error()
                self.assertFalse(succeeded, "disposition unexpectedly succeeded after private-name replacement")
                self.assertEqual(basic_error, 5)
                self.assertEqual(ex_error, 5)
            finally:
                close_handle(handle)

            # This is an exploratory acceptance assertion: if disposition deletes
            # the published hard link, this API is not a safe private-name cleanup.
            self.assertTrue(
                os.path.isfile(published_path),
                "handle disposition removed the published hard link",
            )
            with open(published_path, "rb") as stream:
                self.assertEqual(stream.read(), b'{"writer":"original"}')
            with open(temporary_path, "rb") as stream:
                self.assertEqual(stream.read(), b'{"writer":"replacement"}')


    @unittest.skipUnless(sys.platform == "win32", "Windows handle-rename probe")
    def test_handle_rename_ex_does_not_move_published_link_after_private_name_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary_path = os.path.join(directory, "private.tmp")
            published_path = os.path.join(directory, "response.json")
            tombstone_path = os.path.join(directory, "cleanup-tombstone.tmp")
            with open(temporary_path, "wb") as stream:
                stream.write(b'{"writer":"original"}')
            os.link(temporary_path, published_path)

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
            set_file_information = kernel32.SetFileInformationByHandle
            set_file_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            set_file_information.restype = wintypes.BOOL

            handle = create_file(
                temporary_path, 0x00010000,
                0x00000001 | 0x00000002 | 0x00000004,
                None, 3, 0x00000080, None,
            )
            self.assertNotEqual(
                handle, ctypes.c_void_p(-1).value,
                f"CreateFileW failed: {ctypes.get_last_error()}",
            )

            try:
                # Replace the private name while preserving the original object
                # through its open handle and the already-published hard link.
                os.unlink(temporary_path)
                with open(temporary_path, "wb") as replacement:
                    replacement.write(b'{"writer":"replacement"}')

                class FileRenameInfoEx(ctypes.Structure):
                    _fields_ = [
                        ("Flags", wintypes.DWORD),
                        ("RootDirectory", wintypes.HANDLE),
                        ("FileNameLength", wintypes.DWORD),
                        ("FileName", wintypes.WCHAR * (len(tombstone_path) + 1)),
                    ]

                rename_info = FileRenameInfoEx()
                rename_info.Flags = 0  # no replace-if-exists
                rename_info.RootDirectory = None
                rename_info.FileNameLength = len(tombstone_path.encode("utf-16-le"))
                rename_info.FileName = tombstone_path
                succeeded = set_file_information(
                    handle, 22, ctypes.byref(rename_info), ctypes.sizeof(rename_info),
                )
                rename_error = 0 if succeeded else ctypes.get_last_error()
                self.assertFalse(succeeded, "handle rename unexpectedly succeeded after private-name replacement")
                self.assertEqual(rename_error, 5)
            finally:
                close_handle(handle)

            # A safe private-name operation must preserve both the published
            # original and the replacement now occupying the old private path.
            self.assertTrue(os.path.isfile(published_path))
            with open(published_path, "rb") as stream:
                self.assertEqual(stream.read(), b'{"writer":"original"}')
            self.assertTrue(os.path.isfile(temporary_path))
            with open(temporary_path, "rb") as stream:
                self.assertEqual(stream.read(), b'{"writer":"replacement"}')
            self.assertFalse(
                os.path.exists(tombstone_path),
                "handle rename moved the published/original object to the tombstone",
            )


    @unittest.skipUnless(sys.platform == "win32", "Windows handle-rename control")
    def test_file_rename_ex_control_works_for_single_link(self):
        with tempfile.TemporaryDirectory() as directory:
            source_path = os.path.join(directory, "private.tmp")
            renamed_path = os.path.join(directory, "renamed.tmp")
            with open(source_path, "wb") as stream:
                stream.write(b"single-link-control")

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
            set_file_information = kernel32.SetFileInformationByHandle
            set_file_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            set_file_information.restype = wintypes.BOOL

            handle = create_file(
                source_path, 0x00010000,
                0x00000001 | 0x00000002 | 0x00000004,
                None, 3, 0x00000080, None,
            )
            self.assertNotEqual(handle, ctypes.c_void_p(-1).value)
            try:
                class FileRenameInfoEx(ctypes.Structure):
                    _fields_ = [
                        ("Flags", wintypes.DWORD),
                        ("RootDirectory", wintypes.HANDLE),
                        ("FileNameLength", wintypes.DWORD),
                        ("FileName", wintypes.WCHAR * (len(renamed_path) + 1)),
                    ]

                info = FileRenameInfoEx()
                info.Flags = 0
                info.RootDirectory = None
                info.FileNameLength = len(renamed_path.encode("utf-16-le"))
                info.FileName = renamed_path
                succeeded = set_file_information(
                    handle, 22, ctypes.byref(info), ctypes.sizeof(info),
                )
                self.assertTrue(
                    succeeded,
                    f"single-link FileRenameInfoEx failed: {ctypes.get_last_error()}",
                )
            finally:
                close_handle(handle)

            self.assertFalse(os.path.exists(source_path))
            with open(renamed_path, "rb") as stream:
                self.assertEqual(stream.read(), b"single-link-control")

    @unittest.skipUnless(sys.platform == "win32", "Windows hard-link rename/disposition control")
    def test_rename_then_disposition_ex_removes_only_private_link(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary_path = os.path.join(directory, "private.tmp")
            published_path = os.path.join(directory, "response.json")
            tombstone_path = os.path.join(directory, "cleanup-tombstone.tmp")
            with open(temporary_path, "wb") as stream:
                stream.write(b'{"writer":"original"}')
            os.link(temporary_path, published_path)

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
            set_file_information = kernel32.SetFileInformationByHandle
            set_file_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            set_file_information.restype = wintypes.BOOL

            handle = create_file(
                temporary_path, 0x00010000,
                0x00000001 | 0x00000002 | 0x00000004,
                None, 3, 0x00000080, None,
            )
            self.assertNotEqual(handle, ctypes.c_void_p(-1).value)
            try:
                class FileRenameInfoEx(ctypes.Structure):
                    _fields_ = [
                        ("Flags", wintypes.DWORD),
                        ("RootDirectory", wintypes.HANDLE),
                        ("FileNameLength", wintypes.DWORD),
                        ("FileName", wintypes.WCHAR * (len(tombstone_path) + 1)),
                    ]

                rename_info = FileRenameInfoEx()
                rename_info.Flags = 0
                rename_info.RootDirectory = None
                rename_info.FileNameLength = len(tombstone_path.encode("utf-16-le"))
                rename_info.FileName = tombstone_path
                renamed = set_file_information(
                    handle, 22, ctypes.byref(rename_info), ctypes.sizeof(rename_info),
                )
                self.assertTrue(
                    renamed,
                    f"hard-link FileRenameInfoEx failed: {ctypes.get_last_error()}",
                )
                self.assertTrue(os.path.isfile(published_path))
                self.assertTrue(os.path.isfile(tombstone_path))

                class FileDispositionInfoEx(ctypes.Structure):
                    _fields_ = [("Flags", wintypes.DWORD)]

                disposition = FileDispositionInfoEx(0x00000001 | 0x00000002)
                deleted = set_file_information(
                    handle, 21, ctypes.byref(disposition), ctypes.sizeof(disposition),
                )
                self.assertTrue(
                    deleted,
                    f"post-rename FileDispositionInfoEx failed: {ctypes.get_last_error()}",
                )
            finally:
                close_handle(handle)

            self.assertTrue(
                os.path.isfile(published_path),
                "handle disposition removed the published hard link",
            )
            with open(published_path, "rb") as stream:
                self.assertEqual(stream.read(), b'{"writer":"original"}')
            self.assertFalse(
                os.path.exists(tombstone_path),
                "private tombstone was not removed",
            )


if __name__ == "__main__":
    unittest.main()
