import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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
                        inbox / "response.json",
                        expected_directory_identity=expected_identity,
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



    @unittest.skipUnless(os.name == "nt", "Windows handle-bound directory publication")
    def test_publish_stays_bound_to_open_inbox_after_path_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            expected_stat = inbox.stat()
            expected_identity = (expected_stat.st_dev, expected_stat.st_ino)
            displaced = root / "displaced-inbox"
            target = inbox / "response.json"
            temporary = ResponseTempFile.create(root)
            try:
                temporary.write_bytes(PAYLOAD)
                original_identity = temporary._windows_handle_identity
                identity_calls = 0

                def replace_directory_path_after_handle_open(handle):
                    nonlocal identity_calls
                    identity = original_identity(handle)
                    identity_calls += 1
                    if identity_calls == 1:
                        inbox.rename(displaced)
                        inbox.mkdir()
                    return identity

                with patch.object(
                    temporary,
                    "_windows_handle_identity",
                    new=replace_directory_path_after_handle_open,
                ):
                    temporary.publish(
                        target,
                        expected_directory_identity=expected_identity,
                    )

                self.assertEqual(identity_calls, 2)
                self.assertFalse(target.exists())
                self.assertEqual((displaced / target.name).read_bytes(), PAYLOAD)
                self.assertEqual(list(inbox.iterdir()), [])
            finally:
                if not temporary.closed:
                    temporary.cleanup()

class UnicodeResponseTempFileTests(unittest.TestCase):
    def test_unicode_directory_and_target_name_publish(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            private_directory = root / "privremeno-čćžšđ"
            inbox = root / "ulaz-čćžšđ"
            private_directory.mkdir()
            inbox.mkdir()
            target = inbox / "odgovor-čćžšđ.json"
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


if __name__ == "__main__":
    unittest.main()
