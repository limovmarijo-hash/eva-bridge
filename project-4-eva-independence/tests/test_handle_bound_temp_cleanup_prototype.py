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
                self.assertTrue(
                    succeeded,
                    "SetFileInformationByHandle failed for both disposition classes: "
                    f"legacy_error={basic_error}, ex_error={ctypes.get_last_error()}",
                )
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


    def test_handle_bound_rename_targets_original_private_link_after_path_replacement(self):
        if sys.platform != "win32":
            self.skipTest("Windows handle-bound rename probe")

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

        # Probe both documented handle-based rename information classes in
        # independent directories. Never replace an existing destination.
        for info_class in (3, 22):
            with self.subTest(file_information_class=info_class):
                with tempfile.TemporaryDirectory() as directory:
                    temporary_path = os.path.join(directory, "private.tmp")
                    published_path = os.path.join(directory, "response.json")
                    renamed_path = os.path.join(
                        directory,
                        "cleanup-legacy.tmp" if info_class == 3 else "cleanup-ex.tmp",
                    )
                    collision_path = os.path.join(directory, "occupied.tmp")
                    original = b'{"writer":"original"}'
                    replacement = b'{"writer":"replacement"}'
                    collision_bytes = b'{"writer":"pre-existing"}'
                    with open(temporary_path, "wb") as stream:
                        stream.write(original)
                    with open(collision_path, "wb") as stream:
                        stream.write(collision_bytes)
                    os.link(temporary_path, published_path)

                    handle = create_file(
                        temporary_path, delete_access, share_all, None,
                        open_existing, file_attribute_normal, None,
                    )
                    self.assertNotEqual(
                        handle, invalid_handle,
                        f"CreateFileW failed: {ctypes.get_last_error()}",
                    )
                    try:
                        # Replace the private pathname while the original file
                        # remains reachable through its handle and published link.
                        os.unlink(temporary_path)
                        with open(temporary_path, "wb") as stream:
                            stream.write(replacement)

                        def build_rename_info(target_name):
                            encoded_name = target_name.encode("utf-16-le")
                            if info_class == 3:
                                class FileRenameInfo(ctypes.Structure):
                                    _fields_ = [
                                        ("ReplaceIfExists", wintypes.BOOLEAN),
                                        ("RootDirectory", wintypes.HANDLE),
                                        ("FileNameLength", wintypes.DWORD),
                                        ("FileName", wintypes.WCHAR * (len(target_name) + 1)),
                                    ]

                                return FileRenameInfo(
                                    False, None, len(encoded_name), target_name
                                )

                            class FileRenameInfoEx(ctypes.Structure):
                                _fields_ = [
                                    ("Flags", wintypes.DWORD),
                                    ("RootDirectory", wintypes.HANDLE),
                                    ("FileNameLength", wintypes.DWORD),
                                    ("FileName", wintypes.WCHAR * (len(target_name) + 1)),
                                ]

                            # Zero flags means no replacement; the destination
                            # must not already exist.
                            return FileRenameInfoEx(
                                0, None, len(encoded_name), target_name
                            )

                        # First prove that the no-replace form refuses a
                        # pre-existing destination and leaves its bytes intact.
                        collision_info = build_rename_info(collision_path)
                        collision_succeeded = set_file_information(
                            handle, info_class, ctypes.byref(collision_info),
                            ctypes.sizeof(collision_info),
                        )
                        self.assertFalse(
                            collision_succeeded,
                            "handle-bound rename replaced an existing destination",
                        )
                        self.assertFalse(os.path.exists(renamed_path))
                        with open(collision_path, "rb") as stream:
                            self.assertEqual(stream.read(), collision_bytes)

                        info = build_rename_info(renamed_path)
                        succeeded = set_file_information(
                            handle, info_class, ctypes.byref(info), ctypes.sizeof(info)
                        )
                        self.assertTrue(
                            succeeded,
                            "SetFileInformationByHandle rename failed for "
                            f"class={info_class}, error={ctypes.get_last_error()}",
                        )
                    finally:
                        close_handle(handle)

                    # Accept only the exact behavior needed by the cleanup design:
                    # rename the original private link, preserve the published link,
                    # and leave the replacement at the old private pathname.
                    self.assertTrue(os.path.isfile(published_path))
                    self.assertTrue(os.path.isfile(temporary_path))
                    self.assertTrue(os.path.isfile(renamed_path))
                    with open(published_path, "rb") as stream:
                        self.assertEqual(stream.read(), original)
                    with open(temporary_path, "rb") as stream:
                        self.assertEqual(stream.read(), replacement)
                    with open(renamed_path, "rb") as stream:
                        self.assertEqual(stream.read(), original)


    def test_handle_bound_rename_publishes_completed_temp_without_second_private_link(self):
        if sys.platform != "win32":
            self.skipTest("Windows handle-bound publication rename probe")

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
            wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
        ]
        set_file_information.restype = wintypes.BOOL

        delete_access = 0x00010000
        share_all = 0x00000001 | 0x00000002 | 0x00000004
        open_existing = 3
        file_attribute_normal = 0x00000080
        invalid_handle = ctypes.c_void_p(-1).value

        # Unlike the cycle-90 race probe, this design never creates a second
        # hard-link name. The completed private file itself is renamed into
        # the final receipt name through its still-open handle.
        for info_class in (3, 22):
            with self.subTest(file_information_class=info_class):
                with tempfile.TemporaryDirectory() as directory:
                    temporary_path = os.path.join(directory, "private.tmp")
                    published_path = os.path.join(directory, "response.json")
                    payload = b'{"probe":"direct handle rename publication"}\n'
                    collision_bytes = b'{"writer":"pre-existing"}'
                    with open(temporary_path, "wb") as stream:
                        stream.write(payload)
                        stream.flush()
                        os.fsync(stream.fileno())

                    handle = create_file(
                        temporary_path, delete_access, share_all, None,
                        open_existing, file_attribute_normal, None,
                    )
                    self.assertNotEqual(
                        handle, invalid_handle,
                        f"CreateFileW failed: {ctypes.get_last_error()}",
                    )
                    try:
                        # Simulate the destination appearing after the source
                        # handle is opened, immediately before no-replace publish.
                        with open(published_path, "wb") as stream:
                            stream.write(collision_bytes)

                        def build_rename_info():
                            encoded_name = published_path.encode("utf-16-le")
                            if info_class == 3:
                                class FileRenameInfo(ctypes.Structure):
                                    _fields_ = [
                                        ("ReplaceIfExists", wintypes.BOOLEAN),
                                        ("RootDirectory", wintypes.HANDLE),
                                        ("FileNameLength", wintypes.DWORD),
                                        ("FileName", wintypes.WCHAR * (len(published_path) + 1)),
                                    ]

                                return FileRenameInfo(
                                    False, None, len(encoded_name), published_path
                                )

                            class FileRenameInfoEx(ctypes.Structure):
                                _fields_ = [
                                    ("Flags", wintypes.DWORD),
                                    ("RootDirectory", wintypes.HANDLE),
                                    ("FileNameLength", wintypes.DWORD),
                                    ("FileName", wintypes.WCHAR * (len(published_path) + 1)),
                                ]

                            return FileRenameInfoEx(
                                0, None, len(encoded_name), published_path
                            )

                        # Create-if-absent behavior must preserve the occupied
                        # destination and leave the private source intact.
                        collision_info = build_rename_info()
                        collision_result = set_file_information(
                            handle, info_class, ctypes.byref(collision_info),
                            ctypes.sizeof(collision_info),
                        )
                        self.assertFalse(
                            collision_result,
                            "direct rename unexpectedly replaced existing receipt",
                        )
                        # Close before opening the source by pathname again:
                        # the probe handle intentionally requests DELETE access only.
                        close_handle(handle)
                        handle = invalid_handle
                        with open(published_path, "rb") as stream:
                            self.assertEqual(stream.read(), collision_bytes)
                        with open(temporary_path, "rb") as stream:
                            self.assertEqual(stream.read(), payload)

                        os.unlink(published_path)
                        handle = create_file(
                            temporary_path, delete_access, share_all, None,
                            open_existing, file_attribute_normal, None,
                        )
                        self.assertNotEqual(
                            handle, invalid_handle,
                            f"reopen for publication failed: {ctypes.get_last_error()}",
                        )
                        publish_info = build_rename_info()
                        succeeded = set_file_information(
                            handle, info_class, ctypes.byref(publish_info),
                            ctypes.sizeof(publish_info),
                        )
                        self.assertTrue(
                            succeeded,
                            "direct handle-bound publication rename failed for "
                            f"class={info_class}, error={ctypes.get_last_error()}",
                        )
                    finally:
                        if handle != invalid_handle:
                            close_handle(handle)

                    self.assertFalse(os.path.exists(temporary_path))
                    self.assertTrue(os.path.isfile(published_path))
                    with open(published_path, "rb") as stream:
                        self.assertEqual(stream.read(), payload)


if __name__ == "__main__":
    unittest.main()
