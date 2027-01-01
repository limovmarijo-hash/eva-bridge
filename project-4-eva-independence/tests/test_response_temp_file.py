import ctypes
import errno
import os
import sys
import tempfile
import unittest
from pathlib import Path

from response_temp_file import ResponseTempFile


PAYLOAD = b'{"schema_version":1,"response_text":"probe"}\n'


class LinuxResponseTempFileTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE tests")
    def test_unnamed_file_publishes_without_private_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            temporary = ResponseTempFile.create(root)
            try:
                self.assertIsNone(temporary.path)
                temporary.write_bytes(PAYLOAD)
                temporary.publish(inbox / "response.json")
            finally:
                self.assertTrue(temporary.cleanup())
            self.assertEqual(list(root.iterdir()), [inbox])
            with open(inbox / "response.json", "rb") as stream:
                self.assertEqual(stream.read(), PAYLOAD)

    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE tests")
    def test_cleanup_after_success_is_idempotent(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            target = inbox / "response.json"
            temporary = ResponseTempFile.create(root)
            temporary.write_bytes(PAYLOAD)
            temporary.publish(target)

            real_close = os.close
            closed_fds = []

            def counted_close(fd):
                closed_fds.append(fd)
                return real_close(fd)

            with patch("response_temp_file.os.close", side_effect=counted_close):
                self.assertTrue(temporary.cleanup())
                self.assertFalse(temporary.cleanup())

            self.assertEqual(len(closed_fds), 1)
            self.assertEqual(closed_fds, [temporary.fd])
            self.assertTrue(temporary.closed)
            self.assertIsNone(temporary.path)
            self.assertEqual(target.read_bytes(), PAYLOAD)
            self.assertEqual(list(root.iterdir()), [inbox])


    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE tests")
    def test_publish_state_survives_directory_close_error_after_link(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            target = inbox / "response.json"
            temporary = ResponseTempFile.create(root)
            try:
                temporary.write_bytes(PAYLOAD)
                real_close = os.close
                closed_fds = []

                def close_then_raise(fd):
                    closed_fds.append(fd)
                    real_close(fd)
                    raise OSError("simulated directory close failure after publication")

                with patch("response_temp_file.os.close", side_effect=close_then_raise):
                    with self.assertRaisesRegex(OSError, "directory close failure"):
                        temporary.publish(target)

                self.assertTrue(target.is_file())
                self.assertEqual(target.read_bytes(), PAYLOAD)
                self.assertTrue(temporary.published)
                self.assertEqual(len(closed_fds), 1)
            finally:
                if not temporary.closed:
                    temporary.cleanup()


    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE tests")
    def test_existing_target_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            target = inbox / "response.json"
            target.write_bytes(b"pre-existing")
            temporary = ResponseTempFile.create(root)
            try:
                temporary.write_bytes(PAYLOAD)
                with self.assertRaises(FileExistsError):
                    temporary.publish(target)
            finally:
                self.assertTrue(temporary.cleanup())
            self.assertEqual(target.read_bytes(), b"pre-existing")


    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE tests")
    def test_cleanup_after_publication_collision_is_idempotent(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            target = inbox / "response.json"
            existing_payload = b'{"writer":"pre-existing"}'
            target.write_bytes(existing_payload)
            temporary = ResponseTempFile.create(root)
            temporary.write_bytes(PAYLOAD)

            with self.assertRaises(FileExistsError):
                temporary.publish(target)

            real_close = os.close
            closed_fds = []

            def counted_close(fd):
                closed_fds.append(fd)
                return real_close(fd)

            with patch("response_temp_file.os.close", side_effect=counted_close):
                self.assertTrue(temporary.cleanup())
                self.assertFalse(temporary.cleanup())

            self.assertEqual(closed_fds, [temporary.fd])
            self.assertTrue(temporary.closed)
            self.assertIsNone(temporary.path)
            self.assertEqual(target.read_bytes(), existing_payload)
            self.assertEqual(list(root.iterdir()), [inbox])


    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE tests")
    def test_process_control_exceptions_after_descriptor_close_keep_cleanup_idempotent(self):
        from unittest.mock import patch

        for exception_type in (KeyboardInterrupt, SystemExit, GeneratorExit):
            with self.subTest(exception_type=exception_type.__name__):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    inbox = root / "inbox"
                    inbox.mkdir()
                    target = inbox / "response.json"
                    temporary = ResponseTempFile.create(root)
                    real_close = os.close
                    closed_fds = []

                    try:
                        temporary.write_bytes(PAYLOAD)
                        temporary.publish(target)

                        def close_then_raise(fd):
                            closed_fds.append(fd)
                            real_close(fd)
                            raise exception_type(
                                "simulated process-control exception after descriptor close"
                            )

                        with patch("response_temp_file.os.close", side_effect=close_then_raise):
                            with self.assertRaises(exception_type):
                                temporary.cleanup()
                            self.assertTrue(temporary.closed)
                            self.assertFalse(temporary.cleanup())

                        self.assertEqual(closed_fds, [temporary.fd])
                        self.assertTrue(temporary.published)
                        self.assertEqual(target.read_bytes(), PAYLOAD)
                        # The real close succeeded before the process-control signal.
                        # Confirm the descriptor is invalid and cannot be closed again.
                        with self.assertRaises(OSError):
                            os.fstat(closed_fds[0])
                        if temporary.path is not None:
                            self.assertFalse(temporary.path.exists())
                    finally:
                        if not temporary.closed:
                            temporary.cleanup()


    def test_cleanup_close_exception_marks_descriptor_closed_and_is_idempotent(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            temporary = ResponseTempFile.create(Path(directory))
            temporary.platform = "linux"
            real_close = os.close
            closed_fds = []

            def close_then_raise(fd):
                closed_fds.append(fd)
                real_close(fd)
                raise OSError("simulated close failure after descriptor close")

            with patch("response_temp_file.os.close", side_effect=close_then_raise):
                with self.assertRaisesRegex(OSError, "simulated close failure"):
                    temporary.cleanup()
                self.assertTrue(temporary.closed)
                self.assertFalse(temporary.cleanup())

            self.assertEqual(closed_fds, [temporary.fd])
            self.assertTrue(temporary.closed)


    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE tests")
    def test_process_control_cleanup_close_failure_before_close_preserves_published_target(self):
        from unittest.mock import patch

        for exception_type in (KeyboardInterrupt, SystemExit, GeneratorExit):
            with self.subTest(exception_type=exception_type.__name__):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    target = root / "response.json"
                    temporary = ResponseTempFile.create(root)
                    real_close = os.close
                    close_attempts = []

                    try:
                        temporary.write_bytes(PAYLOAD)
                        temporary.publish(target)

                        def raise_before_close(fd):
                            close_attempts.append(fd)
                            raise exception_type("temporary descriptor close failed before close")

                        with patch("response_temp_file.os.close", side_effect=raise_before_close):
                            with self.assertRaises(exception_type):
                                temporary.cleanup()

                        self.assertEqual(close_attempts, [temporary.fd])
                        self.assertTrue(temporary.closed)
                        self.assertTrue(temporary.published)
                        self.assertEqual(target.read_bytes(), PAYLOAD)
                        # The injected close failed before closing the descriptor.
                        # Confirm validity, then release it explicitly: production
                        # cleanup must not retry an ambiguous close operation.
                        os.fstat(close_attempts[0])
                    finally:
                        if close_attempts:
                            real_close(close_attempts[0])
                        elif not temporary.closed:
                            temporary.cleanup()


class WindowsResponseTempFileTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_normal_publish_renames_and_disposes_only_private_link(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            target = inbox / "response.json"
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            try:
                temporary.write_bytes(PAYLOAD)
                temporary.publish(target)
                self.assertTrue(temporary.cleanup())
            finally:
                if not temporary.closed:
                    temporary.cleanup()
            self.assertTrue(target.is_file())
            self.assertEqual(target.read_bytes(), PAYLOAD)
            self.assertFalse(temp_path.exists())
            self.assertEqual([p.name for p in root.iterdir()], ["inbox"])

    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_publish_state_survives_directory_handle_close_failure_after_link(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            real_windll = ctypes.WinDLL
            kernel32 = real_windll("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int
            close_calls = []

            class Kernel32Proxy:
                def __init__(self, library):
                    self.library = library

                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_then_report_failure(handle):
                            close_calls.append(handle)
                            self_test.assertTrue(real_close_handle(handle))
                            ctypes.set_last_error(5)
                            return False
                        return close_then_report_failure
                    return getattr(self.library, name)

            def load_library(name, *args, **kwargs):
                library = real_windll(name, *args, **kwargs)
                if name.lower() == "kernel32":
                    return Kernel32Proxy(library)
                return library

            self_test = self
            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                    with self.assertRaisesRegex(OSError, "directory handle close failed"):
                        temporary.publish(target)
                self.assertTrue(temporary.published)
                self.assertTrue(target.is_file())
                self.assertEqual(target.read_bytes(), PAYLOAD)
                self.assertEqual(len(close_calls), 1)
            finally:
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertTrue(target.is_file())
            self.assertEqual(target.read_bytes(), PAYLOAD)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_directory_handle_close_failure_does_not_mask_publication_collision(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            existing_payload = b'{"writer":"pre-existing"}'
            target.write_bytes(existing_payload)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            real_windll = ctypes.WinDLL
            kernel32 = real_windll("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int
            close_calls = []

            class Kernel32Proxy:
                def __init__(self, library):
                    self.library = library

                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_then_report_failure(handle):
                            close_calls.append(handle)
                            self_test.assertTrue(real_close_handle(handle))
                            ctypes.set_last_error(5)
                            return False
                        return close_then_report_failure
                    return getattr(self.library, name)

            def load_library(name, *args, **kwargs):
                library = real_windll(name, *args, **kwargs)
                if name.lower() == "kernel32":
                    return Kernel32Proxy(library)
                return library

            self_test = self
            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                    with self.assertRaises(FileExistsError):
                        temporary.publish(target)
                self.assertFalse(temporary.published)
                self.assertEqual(target.read_bytes(), existing_payload)
                self.assertTrue(temp_path.exists())
                self.assertEqual(len(close_calls), 1)
            finally:
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), existing_payload)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_cleanup_after_success_is_idempotent(self):
        from ctypes import wintypes
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_set_information = kernel32.SetFileInformationByHandle
            real_set_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            real_set_information.restype = wintypes.BOOL

            class SetInformationProxy:
                def __init__(self):
                    self.argtypes = None
                    self.restype = None
                    self.calls = []

                def __call__(self, handle, information_class, information, size):
                    self.calls.append(information_class)
                    return real_set_information(handle, information_class, information, size)

            class Kernel32Proxy:
                def __init__(self):
                    self.SetFileInformationByHandle = SetInformationProxy()

            proxy = Kernel32Proxy()
            with patch("response_temp_file.ctypes.WinDLL", return_value=proxy):
                self.assertTrue(temporary.cleanup())
                self.assertFalse(temporary.cleanup())

            self.assertEqual(proxy.SetFileInformationByHandle.calls, [22, 21])
            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(list(root.iterdir()), [])


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_existing_target_is_not_replaced_and_source_remains_cleanable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            target = inbox / "response.json"
            existing_payload = b'{"writer":"pre-existing target"}'
            target.write_bytes(existing_payload)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            try:
                temporary.write_bytes(PAYLOAD)
                with self.assertRaises(FileExistsError):
                    temporary.publish(target)

                # A rejected no-replace publication must preserve both files.
                self.assertEqual(target.read_bytes(), existing_payload)
                self.assertTrue(temp_path.exists())
                # Read through the already-open source handle. Reopening this
                # DELETE-capable Windows handle by pathname is not a valid
                # assumption about share-mode behavior after native collision.
                current_position = os.lseek(temporary.fd, 0, os.SEEK_CUR)
                try:
                    os.lseek(temporary.fd, 0, os.SEEK_SET)
                    self.assertEqual(os.read(temporary.fd, len(PAYLOAD)), PAYLOAD)
                finally:
                    os.lseek(temporary.fd, current_position, os.SEEK_SET)
                self.assertFalse(temporary.published)

                # The still-open source remains safely cleanable after collision.
                self.assertTrue(temporary.cleanup())
            finally:
                if not temporary.closed:
                    temporary.cleanup()

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), existing_payload)

    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_rename_failure_preserves_private_file_and_closes_handle(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            class SetInformationProxy:
                def __init__(self):
                    self.argtypes = None
                    self.restype = None

                def __call__(self, handle, information_class, information, size):
                    return 0  # Fail the initial FileRenameInfoEx operation.

            class Kernel32Proxy:
                def __init__(self):
                    self.SetFileInformationByHandle = SetInformationProxy()

            with patch("response_temp_file.ctypes.WinDLL", return_value=Kernel32Proxy()):
                self.assertFalse(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertTrue(temp_path.is_file())
            self.assertEqual(temp_path.read_bytes(), PAYLOAD)
            self.assertEqual(list(root.iterdir()), [temp_path])


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_base_exception_during_disposition_preserves_tombstone_and_closes_handle(self):
        from ctypes import wintypes
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_set_information = kernel32.SetFileInformationByHandle
            real_set_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            real_set_information.restype = wintypes.BOOL

            class SetInformationProxy:
                def __init__(self):
                    self.argtypes = None
                    self.restype = None

                def __call__(self, handle, information_class, information, size):
                    if information_class == 21:  # FileDispositionInfoEx
                        raise BaseException("simulated BaseException during disposition")
                    return real_set_information(handle, information_class, information, size)

            class Kernel32Proxy:
                def __init__(self):
                    self.SetFileInformationByHandle = SetInformationProxy()

            real_close = os.close
            closed_fds = []

            def counted_close(fd):
                closed_fds.append(fd)
                return real_close(fd)

            with patch("response_temp_file.ctypes.WinDLL", return_value=Kernel32Proxy()):
                with patch("response_temp_file.os.close", side_effect=counted_close):
                    with self.assertRaisesRegex(BaseException, "during disposition"):
                        temporary.cleanup()
                    self.assertFalse(temporary.cleanup())

            self.assertEqual(closed_fds, [temporary.fd])
            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            tombstones = list(root.glob(f"{temp_path.name}.cleanup-*"))
            self.assertEqual(len(tombstones), 1)
            self.assertEqual(tombstones[0].read_bytes(), PAYLOAD)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_base_exception_during_rename_preserves_private_file_and_closes_handle(self):
        from ctypes import wintypes
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_set_information = kernel32.SetFileInformationByHandle
            real_set_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            real_set_information.restype = wintypes.BOOL

            class SetInformationProxy:
                def __init__(self):
                    self.argtypes = None
                    self.restype = None

                def __call__(self, handle, information_class, information, size):
                    if information_class == 22:  # FileRenameInfoEx
                        raise BaseException("simulated BaseException during rename")
                    return real_set_information(handle, information_class, information, size)

            class Kernel32Proxy:
                def __init__(self):
                    self.SetFileInformationByHandle = SetInformationProxy()

            real_close = os.close
            closed_fds = []

            def counted_close(fd):
                closed_fds.append(fd)
                return real_close(fd)

            with patch("response_temp_file.ctypes.WinDLL", return_value=Kernel32Proxy()):
                with patch("response_temp_file.os.close", side_effect=counted_close):
                    with self.assertRaisesRegex(BaseException, "during rename"):
                        temporary.cleanup()
                    self.assertFalse(temporary.cleanup())

            self.assertEqual(closed_fds, [temporary.fd])
            self.assertTrue(temporary.closed)
            self.assertTrue(temp_path.is_file())
            self.assertEqual(temp_path.read_bytes(), PAYLOAD)
            tombstones = list(root.glob(f"{temp_path.name}.cleanup-*"))
            self.assertEqual(tombstones, [])
            self.assertEqual(list(root.iterdir()), [temp_path])


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_disposition_failure_leaves_tombstone_and_closes_handle(self):
        from ctypes import wintypes
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            # Keep the real rename call, but force only the later disposition
            # call to fail so the post-rename recovery state is observable.
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_set_information = kernel32.SetFileInformationByHandle
            real_set_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            real_set_information.restype = wintypes.BOOL

            class SetInformationProxy:
                def __init__(self):
                    self.argtypes = None
                    self.restype = None

                def __call__(self, handle, information_class, information, size):
                    if information_class == 21:  # FileDispositionInfoEx
                        return 0
                    return real_set_information(handle, information_class, information, size)

            class Kernel32Proxy:
                def __init__(self):
                    self.SetFileInformationByHandle = SetInformationProxy()

            with patch("response_temp_file.ctypes.WinDLL", return_value=Kernel32Proxy()):
                self.assertFalse(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            tombstones = list(root.glob(f"{temp_path.name}.cleanup-*"))
            self.assertEqual(len(tombstones), 1)
            self.assertEqual(tombstones[0].read_bytes(), PAYLOAD)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_replaced_private_name_fails_closed_without_deleting_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            target = inbox / "response.json"
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            try:
                temporary.write_bytes(PAYLOAD)
                temporary.publish(target)
                os.unlink(temp_path)
                replacement = b'{"writer":"replacement"}'
                temp_path.write_bytes(replacement)
                self.assertFalse(temporary.cleanup())
            finally:
                if not temporary.closed:
                    temporary.cleanup()
            self.assertEqual(temp_path.read_bytes(), replacement)
            self.assertEqual(target.read_bytes(), PAYLOAD)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_cleanup_after_rename_failure_is_idempotent(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            class SetInformationProxy:
                def __init__(self):
                    self.argtypes = None
                    self.restype = None
                    self.calls = []

                def __call__(self, handle, information_class, information, size):
                    self.calls.append(information_class)
                    return 0

            class Kernel32Proxy:
                def __init__(self):
                    self.SetFileInformationByHandle = SetInformationProxy()

            kernel32 = Kernel32Proxy()
            with patch("response_temp_file.ctypes.WinDLL", return_value=kernel32):
                self.assertFalse(temporary.cleanup())
                self.assertFalse(temporary.cleanup())

            self.assertEqual(kernel32.SetFileInformationByHandle.calls, [22])
            self.assertTrue(temporary.closed)
            self.assertTrue(temp_path.is_file())
            self.assertEqual(temp_path.read_bytes(), PAYLOAD)
            self.assertEqual(list(root.iterdir()), [temp_path])

    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_cleanup_after_disposition_failure_is_idempotent(self):
        from ctypes import wintypes
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_set_information = kernel32.SetFileInformationByHandle
            real_set_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            real_set_information.restype = wintypes.BOOL

            class SetInformationProxy:
                def __init__(self):
                    self.argtypes = None
                    self.restype = None
                    self.calls = []

                def __call__(self, handle, information_class, information, size):
                    self.calls.append(information_class)
                    if information_class == 21:
                        return 0
                    return real_set_information(handle, information_class, information, size)

            class Kernel32Proxy:
                def __init__(self):
                    self.SetFileInformationByHandle = SetInformationProxy()

            proxy = Kernel32Proxy()
            with patch("response_temp_file.ctypes.WinDLL", return_value=proxy):
                self.assertFalse(temporary.cleanup())
                self.assertFalse(temporary.cleanup())

            self.assertEqual(proxy.SetFileInformationByHandle.calls, [22, 21])
            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            tombstones = list(root.glob(f"{temp_path.name}.cleanup-*"))
            self.assertEqual(len(tombstones), 1)
            self.assertEqual(tombstones[0].read_bytes(), PAYLOAD)
            self.assertEqual(list(root.iterdir()), tombstones)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_cleanup_after_publication_collision_is_idempotent(self):
        from ctypes import wintypes
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            target = inbox / "response.json"
            existing_payload = b'{"writer":"pre-existing"}'
            target.write_bytes(existing_payload)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            with self.assertRaises(FileExistsError):
                temporary.publish(target)
            self.assertTrue(temp_path.exists())

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_set_information = kernel32.SetFileInformationByHandle
            real_set_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            real_set_information.restype = wintypes.BOOL

            class SetInformationProxy:
                def __init__(self):
                    self.argtypes = None
                    self.restype = None
                    self.calls = []

                def __call__(self, handle, information_class, information, size):
                    self.calls.append(information_class)
                    return real_set_information(handle, information_class, information, size)

            class Kernel32Proxy:
                def __init__(self):
                    self.SetFileInformationByHandle = SetInformationProxy()

            proxy = Kernel32Proxy()
            with patch("response_temp_file.ctypes.WinDLL", return_value=proxy):
                self.assertTrue(temporary.cleanup())
                self.assertFalse(temporary.cleanup())

            self.assertEqual(proxy.SetFileInformationByHandle.calls, [22, 21])
            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), existing_payload)
            self.assertEqual(list(inbox.iterdir()), [target])



    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_tombstone_name_collision_preserves_both_files_and_is_idempotent(self):
        from ctypes import wintypes
        from types import SimpleNamespace
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            # Force the private cleanup destination to collide with an existing
            # file. The no-replace rename must preserve both files byte-for-byte.
            tombstone = temp_path.with_name(f"{temp_path.name}.cleanup-fixed")
            sentinel = b'{"writer":"pre-existing tombstone"}'
            tombstone.write_bytes(sentinel)

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_set_information = kernel32.SetFileInformationByHandle
            real_set_information.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
            ]
            real_set_information.restype = wintypes.BOOL

            class SetInformationProxy:
                def __init__(self):
                    self.argtypes = None
                    self.restype = None
                    self.calls = []

                def __call__(self, handle, information_class, information, size):
                    self.calls.append(information_class)
                    return real_set_information(handle, information_class, information, size)

            class Kernel32Proxy:
                def __init__(self):
                    self.SetFileInformationByHandle = SetInformationProxy()

            proxy = Kernel32Proxy()
            with patch("response_temp_file.uuid.uuid4", return_value=SimpleNamespace(hex="fixed")):
                with patch("response_temp_file.ctypes.WinDLL", return_value=proxy):
                    self.assertFalse(temporary.cleanup())
                    self.assertFalse(temporary.cleanup())

            self.assertEqual(proxy.SetFileInformationByHandle.calls, [22])
            self.assertTrue(temporary.closed)
            self.assertTrue(temp_path.is_file())
            self.assertEqual(temp_path.read_bytes(), PAYLOAD)
            self.assertTrue(tombstone.is_file())
            self.assertEqual(tombstone.read_bytes(), sentinel)
            self.assertEqual({p.name for p in root.iterdir()}, {temp_path.name, tombstone.name})



    @unittest.skipUnless(os.name == "nt", "Windows handle-bound cleanup tests")
    def test_cleanup_api_setup_exception_closes_once_and_preserves_private_file(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            real_close = os.close
            closed_fds = []

            def counted_close(fd):
                closed_fds.append(fd)
                return real_close(fd)

            with patch("response_temp_file.ctypes.WinDLL", side_effect=OSError("simulated native API load failure")):
                with patch("response_temp_file.os.close", side_effect=counted_close):
                    with self.assertRaisesRegex(OSError, "simulated native API load failure"):
                        temporary.cleanup()
                    self.assertFalse(temporary.cleanup())

            self.assertEqual(closed_fds, [temporary.fd])
            self.assertTrue(temporary.closed)
            self.assertTrue(temp_path.is_file())
            self.assertEqual(temp_path.read_bytes(), PAYLOAD)
            self.assertEqual(list(root.iterdir()), [temp_path])

    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_close_exception_after_publication_keeps_published_state(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            real_windll = ctypes.WinDLL
            kernel32 = real_windll("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int
            close_calls = []

            class Kernel32Proxy:
                def __init__(self, library):
                    self.library = library

                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_then_raise(handle):
                            close_calls.append(handle)
                            self_test.assertTrue(real_close_handle(handle))
                            raise RuntimeError("simulated CloseHandle wrapper exception")
                        return close_then_raise
                    return getattr(self.library, name)

            def load_library(name, *args, **kwargs):
                library = real_windll(name, *args, **kwargs)
                if name.lower() == "kernel32":
                    return Kernel32Proxy(library)
                return library

            self_test = self
            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                    with self.assertRaisesRegex(RuntimeError, "simulated CloseHandle"):
                        temporary.publish(target)
                self.assertTrue(temporary.published)
                self.assertTrue(target.is_file())
                self.assertEqual(target.read_bytes(), PAYLOAD)
                self.assertEqual(len(close_calls), 1)
            finally:
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), PAYLOAD)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_closed_directory_handle_is_invalid_before_published_target_is_opened(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            real_windll = ctypes.WinDLL
            kernel32 = real_windll("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int
            close_calls = []

            class Kernel32Proxy:
                def __init__(self, library):
                    self.library = library

                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_then_raise(handle):
                            close_calls.append(handle)
                            self_test.assertTrue(real_close_handle(handle))
                            raise RuntimeError("simulated CloseHandle wrapper exception")
                        return close_then_raise
                    return getattr(self.library, name)

            def load_library(name, *args, **kwargs):
                library = real_windll(name, *args, **kwargs)
                if name.lower() == "kernel32":
                    return Kernel32Proxy(library)
                return library

            self_test = self
            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                    with self.assertRaisesRegex(RuntimeError, "simulated CloseHandle"):
                        temporary.publish(target)

                self.assertEqual(len(close_calls), 1)
                get_file_information = kernel32.GetFileInformationByHandle
                get_file_information.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
                get_file_information.restype = ctypes.c_int
                information = ctypes.create_string_buffer(52)
                # Probe the closed handle before opening the published target;
                # otherwise that open could reuse the numeric HANDLE value.
                # Clear ctypes' thread-local last-error slot so a stale value
                # cannot make a failed API call appear to report error 6.
                ctypes.set_last_error(0)
                self.assertFalse(
                    get_file_information(close_calls[0], ctypes.byref(information))
                )
                self.assertEqual(
                    ctypes.get_last_error(), 6,
                    "closed HANDLE must report ERROR_INVALID_HANDLE",
                )
                self.assertTrue(temporary.published)
                self.assertTrue(target.is_file())
                self.assertEqual(target.read_bytes(), PAYLOAD)
            finally:
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), PAYLOAD)

    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_close_exception_does_not_mask_publication_collision(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            existing_payload = b'{"writer":"pre-existing"}'
            target.write_bytes(existing_payload)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            real_windll = ctypes.WinDLL
            kernel32 = real_windll("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int
            close_calls = []

            class Kernel32Proxy:
                def __init__(self, library):
                    self.library = library

                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_then_raise(handle):
                            close_calls.append(handle)
                            self_test.assertTrue(real_close_handle(handle))
                            raise RuntimeError("simulated secondary CloseHandle exception")
                        return close_then_raise
                    return getattr(self.library, name)

            def load_library(name, *args, **kwargs):
                library = real_windll(name, *args, **kwargs)
                if name.lower() == "kernel32":
                    return Kernel32Proxy(library)
                return library

            self_test = self
            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                    with self.assertRaises(FileExistsError):
                        temporary.publish(target)
                self.assertFalse(temporary.published)
                self.assertEqual(target.read_bytes(), existing_payload)
                self.assertTrue(temp_path.exists())
                self.assertEqual(len(close_calls), 1)
            finally:
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), existing_payload)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_process_interrupt_during_close_is_not_suppressed_by_publication_error(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            existing_payload = b'{"writer":"pre-existing"}'
            target.write_bytes(existing_payload)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            real_windll = ctypes.WinDLL
            kernel32 = real_windll("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int
            close_calls = []

            class Kernel32Proxy:
                def __init__(self, library):
                    self.library = library

                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_then_interrupt(handle):
                            close_calls.append(handle)
                            self_test.assertTrue(real_close_handle(handle))
                            raise KeyboardInterrupt("simulated process interrupt during close")
                        return close_then_interrupt
                    return getattr(self.library, name)

            def load_library(name, *args, **kwargs):
                library = real_windll(name, *args, **kwargs)
                if name.lower() == "kernel32":
                    return Kernel32Proxy(library)
                return library

            self_test = self
            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                    with self.assertRaisesRegex(KeyboardInterrupt, "process interrupt"):
                        temporary.publish(target)
                self.assertFalse(temporary.published)
                self.assertEqual(target.read_bytes(), existing_payload)
                self.assertTrue(temp_path.exists())
                self.assertEqual(len(close_calls), 1)
            finally:
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), existing_payload)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_base_exception_from_directory_close_does_not_mask_publication_error(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            temporary.write_bytes(PAYLOAD)

            real_windll = ctypes.WinDLL
            kernel32 = real_windll("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int
            close_calls = []

            class Kernel32Proxy:
                def __init__(self, library):
                    self.library = library

                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_then_raise(handle):
                            close_calls.append(handle)
                            self_test.assertTrue(real_close_handle(handle))
                            raise BaseException("secondary directory close BaseException")
                        return close_then_raise
                    return getattr(self.library, name)

            class NtdllProxy:
                def __getattr__(self, name):
                    if name == "NtSetInformationFile":
                        return lambda *args: 0xC000000D  # STATUS_INVALID_PARAMETER
                    raise AttributeError(name)

            proxy = Kernel32Proxy(kernel32)

            def load_library(name, *args, **kwargs):
                if name.lower() == "kernel32":
                    return proxy
                if name.lower() == "ntdll":
                    return NtdllProxy()
                return real_windll(name, *args, **kwargs)

            self_test = self
            with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                with self.assertRaisesRegex(OSError, "NtSetInformationFile.*NTSTATUS=0xC000000D"):
                    temporary.publish(target)

            self.assertEqual(len(close_calls), 1)
            self.assertFalse(temporary.published)
            self.assertTrue(temp_path.is_file())
            position = os.lseek(temporary.fd, 0, os.SEEK_CUR)
            try:
                os.lseek(temporary.fd, 0, os.SEEK_SET)
                self.assertEqual(os.read(temporary.fd, len(PAYLOAD)), PAYLOAD)
            finally:
                os.lseek(temporary.fd, position, os.SEEK_SET)
            self.assertFalse(target.exists())
            self.assertTrue(temporary.cleanup())
            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())


class WindowsDirectoryCloseFalseReturnPreservationTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_false_directory_close_return_does_not_mask_publication_collision(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            existing_payload = b'{"writer":"pre-existing"}'
            target.write_bytes(existing_payload)
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int
            close_calls = []

            class Kernel32Proxy:
                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_return_false(handle):
                            close_calls.append(handle)
                            ctypes.set_last_error(6)
                            return 0
                        return close_return_false
                    return getattr(kernel32, name)

            class NtdllProxy:
                def __getattr__(self, name):
                    if name == "NtSetInformationFile":
                        return lambda *args: 0xC0000035  # STATUS_OBJECT_NAME_COLLISION
                    raise AttributeError(name)

            def load_library(name, *args, **kwargs):
                if name.lower() == "kernel32":
                    return Kernel32Proxy()
                if name.lower() == "ntdll":
                    return NtdllProxy()
                return ctypes.WinDLL(name, *args, **kwargs)

            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                    with self.assertRaises(FileExistsError):
                        temporary.publish(target)

                self.assertEqual(len(close_calls), 1)
                self.assertFalse(temporary.published)
                self.assertTrue(temp_path.is_file())
                # Windows sharing rules can deny a second pathname open while
                # the DELETE-capable temporary handle is still owned by us.
                # Verify bytes through that already-open CRT descriptor.
                position = os.lseek(temporary.fd, 0, os.SEEK_CUR)
                try:
                    os.lseek(temporary.fd, 0, os.SEEK_SET)
                    self.assertEqual(os.read(temporary.fd, len(PAYLOAD)), PAYLOAD)
                finally:
                    os.lseek(temporary.fd, position, os.SEEK_SET)
                self.assertEqual(target.read_bytes(), existing_payload)
            finally:
                # The proxy deliberately simulates FALSE without releasing the
                # native handle; release that test-owned handle exactly once.
                for handle in close_calls:
                    self.assertTrue(real_close_handle(handle))
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), existing_payload)

class ResponseTempDirectoryIdentityTests(unittest.TestCase):
    def test_replaced_inbox_directory_fails_before_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            expected_stat = inbox.stat()
            expected_identity = (expected_stat.st_dev, expected_stat.st_ino)
            displaced = root / "displaced-inbox"
            temporary = ResponseTempFile.create(root)
            try:
                temporary.write_bytes(PAYLOAD)
                inbox.rename(displaced)
                inbox.mkdir()
                with self.assertRaises(OSError):
                    temporary.publish(
                        inbox / "response.json",                        expected_directory_identity=expected_identity,
                    )
            finally:
                temporary.cleanup()
            self.assertFalse((inbox / "response.json").exists())
            self.assertEqual(list(inbox.iterdir()), [])
            self.assertEqual(list(displaced.iterdir()), [])


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_replaced_source_path_fails_closed_before_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            target = inbox / "response.json"
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            try:
                temporary.write_bytes(PAYLOAD)
                os.unlink(temp_path)
                replacement = b'{"writer":"replacement"}'
                temp_path.write_bytes(replacement)
                with self.assertRaises(OSError):
                    temporary.publish(target)
                self.assertFalse(target.exists())
                self.assertEqual(temp_path.read_bytes(), replacement)
            finally:
                temporary.cleanup()
            self.assertEqual(temp_path.read_bytes(), replacement)


class UnicodeResponseTempFileTests(unittest.TestCase):
    def test_unicode_directory_and_target_name_publish(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Supplementary-plane characters occupy two UTF-16 code units
            # on Windows even though Python len() counts one code point.
            private_directory = root / "privremeno-🧭-čćžšđ"
            inbox = root / "ulaz-🧭-čćžšđ"
            private_directory.mkdir()
            inbox.mkdir()
            target = inbox / "odgovor-🧭-čćžšđ.json"
            temporary = ResponseTempFile.create(private_directory)
            try:
                temporary.write_bytes(PAYLOAD)
                temporary.publish(target)
            finally:
                self.assertTrue(temporary.cleanup())
            self.assertTrue(target.is_file())
            self.assertEqual(target.read_bytes(), PAYLOAD)
            if temporary.path is not None:
                self.assertFalse(temporary.path.exists())




    @unittest.skipUnless(os.name == "nt", "Windows handle-bound creation")
    def test_descriptor_close_base_exception_does_not_mask_creation_error(self):
        import msvcrt
        from unittest.mock import patch

        real_mkstemp = tempfile.mkstemp
        real_open = os.open
        real_fstat = os.fstat
        real_close = os.close
        created_paths = []
        initial_fds = []
        cleanup_fds = []
        fstat_calls = []
        close_calls = []

        def capture_mkstemp(*args, **kwargs):
            fd, raw_path = real_mkstemp(*args, **kwargs)
            initial_fds.append(fd)
            created_paths.append(Path(raw_path))
            return fd, raw_path

        def open_reopened_handle(_handle, flags):
            fd = real_open(created_paths[0], flags)
            cleanup_fds.append(fd)
            return fd

        def fail_reopened_identity(fd):
            fstat_calls.append(fd)
            if len(fstat_calls) == 1:
                return real_fstat(fd)
            raise OSError("primary reopened identity inspection failure")

        def close_then_raise(fd):
            close_calls.append(fd)
            result = real_close(fd)
            if fd in cleanup_fds:
                raise BaseException("secondary descriptor close BaseException")
            return result

        class NativeFunction:
            def __init__(self, callback):
                self.callback = callback
                self.argtypes = None
                self.restype = None

            def __call__(self, *args):
                return self.callback(*args)

        class Kernel32Proxy:
            CreateFileW = NativeFunction(lambda *args: 123)
            CloseHandle = NativeFunction(lambda handle: 1)

        with patch("response_temp_file.tempfile.mkstemp", side_effect=capture_mkstemp):
            with patch("response_temp_file.ctypes.WinDLL", return_value=Kernel32Proxy()):
                with patch("msvcrt.open_osfhandle", side_effect=open_reopened_handle):
                    with patch("response_temp_file.os.fstat", side_effect=fail_reopened_identity):
                        with patch("response_temp_file.os.close", side_effect=close_then_raise):
                            with self.assertRaisesRegex(
                                OSError, "primary reopened identity inspection failure"
                            ):
                                ResponseTempFile._create_windows(Path(tempfile.gettempdir()))

        self.assertEqual(len(created_paths), 1)
        self.assertEqual(close_calls, [initial_fds[0], cleanup_fds[0]])
        self.assertEqual(len(close_calls), 2)
        self.assertTrue(created_paths[0].is_file())
        self.assertEqual(created_paths[0].read_bytes(), b"")
        created_paths[0].unlink()


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound creation")
    def test_native_handle_close_base_exception_does_not_mask_conversion_error(self):
        import msvcrt
        from unittest.mock import patch

        real_mkstemp = tempfile.mkstemp
        created_paths = []
        close_calls = []

        def capture_mkstemp(*args, **kwargs):
            fd, raw_path = real_mkstemp(*args, **kwargs)
            created_paths.append(Path(raw_path))
            return fd, raw_path

        def fail_close_handle(handle):
            close_calls.append(handle)
            raise BaseException("secondary native handle close BaseException")

        class NativeFunction:
            def __init__(self, callback):
                self.callback = callback
                self.argtypes = None
                self.restype = None

            def __call__(self, *args):
                return self.callback(*args)

        class Kernel32Proxy:
            CreateFileW = NativeFunction(lambda *args: 123)
            CloseHandle = NativeFunction(fail_close_handle)

        with patch("response_temp_file.tempfile.mkstemp", side_effect=capture_mkstemp):
            with patch("response_temp_file.ctypes.WinDLL", return_value=Kernel32Proxy()):
                with patch(
                    "msvcrt.open_osfhandle",
                    side_effect=OSError("primary handle-to-descriptor conversion failure"),
                ):
                    with self.assertRaisesRegex(
                        OSError, "primary handle-to-descriptor conversion failure"
                    ):
                        ResponseTempFile._create_windows(Path(tempfile.gettempdir()))

        self.assertEqual(close_calls, [123])
        self.assertEqual(len(created_paths), 1)
        self.assertTrue(created_paths[0].is_file())
        self.assertEqual(created_paths[0].read_bytes(), b"")
        created_paths[0].unlink()


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound creation")
    def test_native_handle_close_process_control_exceptions_are_propagated(self):
        import msvcrt
        from unittest.mock import patch

        for exception_type in (KeyboardInterrupt, SystemExit, GeneratorExit):
            with self.subTest(exception_type=exception_type.__name__):
                created_paths = []
                close_calls = []
                original_mkstemp = tempfile.mkstemp

                def capture_mkstemp(*args, **kwargs):
                    fd, raw_path = original_mkstemp(*args, **kwargs)
                    created_paths.append(Path(raw_path))
                    return fd, raw_path

                def fail_close_handle(handle):
                    close_calls.append(handle)
                    raise exception_type("simulated process-control exception during native handle close")

                class NativeFunction:
                    def __init__(self, callback):
                        self.callback = callback
                        self.argtypes = None
                        self.restype = None

                    def __call__(self, *args):
                        return self.callback(*args)

                class Kernel32Proxy:
                    CreateFileW = NativeFunction(lambda *args: 123)
                    CloseHandle = NativeFunction(fail_close_handle)

                try:
                    with patch("response_temp_file.tempfile.mkstemp", side_effect=capture_mkstemp):
                        with patch("response_temp_file.ctypes.WinDLL", return_value=Kernel32Proxy()):
                            with patch(
                                "msvcrt.open_osfhandle",
                                side_effect=OSError("primary handle-to-descriptor conversion failure"),
                            ):
                                with self.assertRaises(exception_type):
                                    ResponseTempFile._create_windows(Path(tempfile.gettempdir()))

                    self.assertEqual(close_calls, [123])
                    self.assertEqual(len(created_paths), 1)
                    self.assertTrue(created_paths[0].is_file())
                    self.assertEqual(created_paths[0].read_bytes(), b"")
                finally:
                    for created_path in created_paths:
                        if created_path.exists():
                            created_path.unlink()


class WindowsInitialDescriptorFailureTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows initial descriptor cleanup")
    def test_initial_fstat_failure_closes_descriptor_and_preserves_error_precedence(self):
        from unittest.mock import patch

        real_mkstemp = tempfile.mkstemp
        real_close = os.close
        close_error_types = (
            RuntimeError,
            BaseException,
            KeyboardInterrupt,
            SystemExit,
            GeneratorExit,
        )

        for close_error_type in close_error_types:
            with self.subTest(close_error=close_error_type.__name__):
                created_paths = []
                created_fds = []
                close_calls = []

                def capture_mkstemp(*args, **kwargs):
                    fd, raw_path = real_mkstemp(*args, **kwargs)
                    created_fds.append(fd)
                    created_paths.append(Path(raw_path))
                    return fd, raw_path

                def fail_initial_fstat(fd):
                    raise OSError("primary initial descriptor inspection failure")

                def close_then_raise(fd):
                    close_calls.append(fd)
                    real_close(fd)
                    raise close_error_type("secondary initial descriptor close failure")

                try:
                    with patch("response_temp_file.tempfile.mkstemp", side_effect=capture_mkstemp):
                        with patch("response_temp_file.os.fstat", side_effect=fail_initial_fstat):
                            with patch("response_temp_file.os.close", side_effect=close_then_raise):
                                if close_error_type in (KeyboardInterrupt, SystemExit, GeneratorExit):
                                    with self.assertRaises(close_error_type):
                                        ResponseTempFile._create_windows(Path(tempfile.gettempdir()))
                                else:
                                    with self.assertRaisesRegex(
                                        OSError, "primary initial descriptor inspection failure"
                                    ):
                                        ResponseTempFile._create_windows(Path(tempfile.gettempdir()))

                    self.assertEqual(close_calls, created_fds)
                    self.assertEqual(len(created_paths), 1)
                    self.assertTrue(created_paths[0].is_file())
                    self.assertEqual(created_paths[0].read_bytes(), b"")
                finally:
                    for created_path in created_paths:
                        if created_path.exists():
                            created_path.unlink()


class LinuxDirectoryClosePrimaryErrorTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE publication")
    def test_directory_close_failure_does_not_mask_publication_error(self):
        from unittest.mock import patch

        close_error_types = (
            RuntimeError,
            BaseException,
            KeyboardInterrupt,
            SystemExit,
            GeneratorExit,
        )
        for close_error_type in close_error_types:
            with self.subTest(close_error=close_error_type.__name__):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    target = root / "response.json"
                    existing_payload = b'{"writer":"pre-existing"}'
                    target.write_bytes(existing_payload)
                    temporary = ResponseTempFile.create(root)
                    real_close = os.close
                    closed_fds = []

                    def close_then_raise(fd):
                        closed_fds.append(fd)
                        real_close(fd)
                        raise close_error_type("secondary Linux directory-fd close failure")

                    try:
                        temporary.write_bytes(PAYLOAD)
                        with patch("response_temp_file.os.close", side_effect=close_then_raise):
                            if close_error_type in (
                                KeyboardInterrupt, SystemExit, GeneratorExit
                            ):
                                with self.assertRaises(close_error_type):
                                    temporary.publish(target)
                            else:
                                with self.assertRaises(FileExistsError):
                                    temporary.publish(target)

                        self.assertEqual(len(closed_fds), 1)
                        self.assertFalse(temporary.published)
                        self.assertEqual(target.read_bytes(), existing_payload)
                    finally:
                        if not temporary.closed:
                            self.assertTrue(temporary.cleanup())


class LinuxDirectoryCloseAfterSuccessfulPublishTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE publication")
    def test_directory_close_failure_reports_error_after_target_is_published(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            temporary = ResponseTempFile.create(root)
            real_close = os.close
            closed_fds = []

            def close_then_raise(fd):
                closed_fds.append(fd)
                real_close(fd)
                raise RuntimeError("secondary directory-fd close failure after publication")

            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.os.close", side_effect=close_then_raise):
                    with self.assertRaisesRegex(
                        RuntimeError, "secondary directory-fd close failure after publication"
                    ):
                        temporary.publish(target)

                self.assertEqual(len(closed_fds), 1)
                self.assertTrue(temporary.published)
                self.assertEqual(target.read_bytes(), PAYLOAD)
            finally:
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())


class LinuxDirectoryCloseAfterSuccessfulPublishProcessControlTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE publication")
    def test_process_control_close_failure_preserves_published_target(self):
        from unittest.mock import patch

        for exception_type in (KeyboardInterrupt, SystemExit, GeneratorExit):
            with self.subTest(exception_type=exception_type.__name__):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    target = root / "response.json"
                    temporary = ResponseTempFile.create(root)
                    real_close = os.close
                    closed_fds = []

                    def close_then_raise(fd):
                        closed_fds.append(fd)
                        real_close(fd)
                        raise exception_type("process-control close failure after publication")

                    try:
                        temporary.write_bytes(PAYLOAD)
                        with patch("response_temp_file.os.close", side_effect=close_then_raise):
                            with self.assertRaises(exception_type):
                                temporary.publish(target)

                        self.assertEqual(len(closed_fds), 1)
                        self.assertTrue(temporary.published)
                        self.assertEqual(target.read_bytes(), PAYLOAD)
                    finally:
                        if not temporary.closed:
                            self.assertTrue(temporary.cleanup())

if __name__ == "__main__":
    unittest.main()


class LinuxDirectoryCloseBeforeSuccessfulPublishProcessControlTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE publication")
    def test_process_control_close_failure_before_close_preserves_published_target(self):
        from unittest.mock import patch

        for exception_type in (KeyboardInterrupt, SystemExit, GeneratorExit):
            with self.subTest(exception_type=exception_type.__name__):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    target = root / "response.json"
                    temporary = ResponseTempFile.create(root)
                    real_close = os.close
                    close_attempts = []

                    def raise_before_close(fd):
                        close_attempts.append(fd)
                        raise exception_type("process-control close failure before close")

                    try:
                        temporary.write_bytes(PAYLOAD)
                        with patch("response_temp_file.os.close", side_effect=raise_before_close):
                            with self.assertRaises(exception_type):
                                temporary.publish(target)

                        self.assertEqual(len(close_attempts), 1)
                        self.assertTrue(temporary.published)
                        self.assertEqual(target.read_bytes(), PAYLOAD)
                        # The injected close failed before closing the directory fd.
                        # Confirm it remains valid, then release it explicitly.
                        os.fstat(close_attempts[0])
                    finally:
                        if close_attempts:
                            real_close(close_attempts[0])
                        if not temporary.closed:
                            self.assertTrue(temporary.cleanup())


class LinuxTemporaryDescriptorPostCloseProcessControlTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE tests")
    def test_process_control_exception_after_descriptor_close_keeps_cleanup_idempotent(self):
        from unittest.mock import patch

        for exception_type in (KeyboardInterrupt, SystemExit, GeneratorExit):
            with self.subTest(exception_type=exception_type.__name__):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    target = root / "response.json"
                    temporary = ResponseTempFile.create(root)
                    real_close = os.close
                    close_attempts = []

                    try:
                        temporary.write_bytes(PAYLOAD)
                        temporary.publish(target)

                        def close_then_raise(fd):
                            close_attempts.append(fd)
                            real_close(fd)
                            raise exception_type("temporary descriptor close failed after close")

                        with patch("response_temp_file.os.close", side_effect=close_then_raise):
                            with self.assertRaises(exception_type):
                                temporary.cleanup()
                            self.assertTrue(temporary.closed)
                            self.assertFalse(temporary.cleanup())

                        self.assertEqual(close_attempts, [temporary.fd])
                        self.assertTrue(temporary.published)
                        # Check the descriptor before opening the published target:
                        # a later open could reuse the just-closed descriptor number.
                        with self.assertRaises(OSError):
                            os.fstat(close_attempts[0])
                        self.assertEqual(target.read_bytes(), PAYLOAD)
                    finally:
                        if not temporary.closed:
                            temporary.cleanup()

class LinuxDirectoryDescriptorInvalidityBeforeReuseTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE publication")
    def test_directory_descriptor_is_invalid_before_published_target_is_opened(self):
        from unittest.mock import patch

        for exception_type in (RuntimeError, KeyboardInterrupt, SystemExit, GeneratorExit):
            with self.subTest(exception_type=exception_type.__name__):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    target = root / "response.json"
                    temporary = ResponseTempFile.create(root)
                    real_close = os.close
                    close_attempts = []

                    def close_then_raise(fd):
                        close_attempts.append(fd)
                        real_close(fd)
                        raise exception_type("directory descriptor close completed before exception")

                    try:
                        temporary.write_bytes(PAYLOAD)
                        with patch("response_temp_file.os.close", side_effect=close_then_raise):
                            with self.assertRaises(exception_type):
                                temporary.publish(target)

                        self.assertEqual(len(close_attempts), 1)
                        self.assertTrue(temporary.published)
                        # Verify invalidity before target.read_bytes() can open a file
                        # and reuse the just-closed directory descriptor number.
                        with self.assertRaises(OSError):
                            os.fstat(close_attempts[0])
                        self.assertEqual(target.read_bytes(), PAYLOAD)
                    finally:
                        if not temporary.closed:
                            self.assertTrue(temporary.cleanup())



class WindowsDirectoryCloseFalseAfterPublicationTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_false_directory_close_after_publication_reports_error_and_preserves_target(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            close_calls = []

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int

            class Kernel32Proxy:
                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_return_false(handle):
                            close_calls.append(handle)
                            ctypes.set_last_error(6)
                            return 0
                        return close_return_false
                    return getattr(kernel32, name)

            class NtdllProxy:
                def __getattr__(self, name):
                    if name == "NtSetInformationFile":
                        # Materialize the successful publication with a real
                        # same-directory hard link, then report NT success.
                        def publish_link(handle, *args):
                            os.link(temp_path, target)
                            return 0
                        return publish_link
                    raise AttributeError(name)

            def load_library(name, *args, **kwargs):
                if name.lower() == "kernel32":
                    return Kernel32Proxy()
                if name.lower() == "ntdll":
                    return NtdllProxy()
                return ctypes.WinDLL(name, *args, **kwargs)

            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                    with self.assertRaisesRegex(
                        OSError, "response directory handle close failed after publication"
                    ) as raised:
                        temporary.publish(target)

                self.assertEqual(raised.exception.errno, 6)
                self.assertEqual(len(close_calls), 1)
                self.assertTrue(temporary.published)
                self.assertTrue(temp_path.is_file())
                self.assertEqual(target.read_bytes(), PAYLOAD)
            finally:
                # CloseHandle(FALSE) deliberately retains the test-owned
                # directory handle; release it once outside the production path.
                for handle in close_calls:
                    self.assertTrue(real_close_handle(handle))
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), PAYLOAD)


class WindowsDirectoryCloseFalseWithoutLastErrorTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_false_directory_close_without_last_error_uses_eio_fallback(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "response.json"
            temporary = ResponseTempFile.create(root)
            temp_path = temporary.path
            self.assertIsNotNone(temp_path)
            close_calls = []

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            real_close_handle = kernel32.CloseHandle
            real_close_handle.argtypes = [ctypes.c_void_p]
            real_close_handle.restype = ctypes.c_int

            class Kernel32Proxy:
                def __getattr__(self, name):
                    if name == "CloseHandle":
                        def close_return_false(handle):
                            close_calls.append(handle)
                            ctypes.set_last_error(0)
                            return 0
                        return close_return_false
                    return getattr(kernel32, name)

            class NtdllProxy:
                def __getattr__(self, name):
                    if name == "NtSetInformationFile":
                        def publish_link(handle, *args):
                            os.link(temp_path, target)
                            return 0
                        return publish_link
                    raise AttributeError(name)

            def load_library(name, *args, **kwargs):
                if name.lower() == "kernel32":
                    return Kernel32Proxy()
                if name.lower() == "ntdll":
                    return NtdllProxy()
                return ctypes.WinDLL(name, *args, **kwargs)

            try:
                temporary.write_bytes(PAYLOAD)
                with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                    with self.assertRaisesRegex(
                        OSError, "response directory handle close failed after publication"
                    ) as raised:
                        temporary.publish(target)

                self.assertEqual(raised.exception.errno, errno.EIO)
                self.assertEqual(len(close_calls), 1)
                self.assertTrue(temporary.published)
                self.assertEqual(target.read_bytes(), PAYLOAD)
            finally:
                # CloseHandle(FALSE) deliberately retains the test-owned
                # native handle; release it once outside the production path.
                for handle in close_calls:
                    self.assertTrue(real_close_handle(handle))
                if not temporary.closed:
                    self.assertTrue(temporary.cleanup())

            self.assertTrue(temporary.closed)
            self.assertFalse(temp_path.exists())
            self.assertEqual(target.read_bytes(), PAYLOAD)


class WindowsDirectoryCloseProcessControlAfterPublicationTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows handle-bound publication")
    def test_process_control_close_exception_after_publication_preserves_target(self):
        from unittest.mock import patch

        for exception_type in (KeyboardInterrupt, SystemExit, GeneratorExit):
            with self.subTest(exception_type=exception_type.__name__):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    target = root / "response.json"
                    temporary = ResponseTempFile.create(root)
                    temp_path = temporary.path
                    self.assertIsNotNone(temp_path)
                    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
                    real_close_handle = kernel32.CloseHandle
                    real_close_handle.argtypes = [ctypes.c_void_p]
                    real_close_handle.restype = ctypes.c_int
                    close_calls = []

                    class Kernel32Proxy:
                        def __getattr__(self, name):
                            if name == "CloseHandle":
                                def close_then_raise(handle):
                                    close_calls.append(handle)
                                    self_test.assertTrue(real_close_handle(handle))
                                    raise exception_type(
                                        "simulated process-control exception after publication"
                                    )
                                return close_then_raise
                            return getattr(kernel32, name)

                    class NtdllProxy:
                        def __getattr__(self, name):
                            if name == "NtSetInformationFile":
                                def publish_link(handle, *args):
                                    os.link(temp_path, target)
                                    return 0
                                return publish_link
                            raise AttributeError(name)

                    def load_library(name, *args, **kwargs):
                        if name.lower() == "kernel32":
                            return Kernel32Proxy()
                        if name.lower() == "ntdll":
                            return NtdllProxy()
                        return ctypes.WinDLL(name, *args, **kwargs)

                    self_test = self
                    try:
                        temporary.write_bytes(PAYLOAD)
                        with patch("response_temp_file.ctypes.WinDLL", side_effect=load_library):
                            with self.assertRaisesRegex(
                                exception_type, "process-control exception after publication"
                            ):
                                temporary.publish(target)

                        self.assertEqual(len(close_calls), 1)
                        self.assertTrue(temporary.published)
                        self.assertTrue(temp_path.is_file())
                        self.assertEqual(target.read_bytes(), PAYLOAD)
                    finally:
                        # The injected native close succeeds before raising; only
                        # the private temporary link remains for production cleanup.
                        if not temporary.closed:
                            self.assertTrue(temporary.cleanup())

                    self.assertTrue(temporary.closed)
                    self.assertFalse(temp_path.exists())
                    self.assertEqual(target.read_bytes(), PAYLOAD)
