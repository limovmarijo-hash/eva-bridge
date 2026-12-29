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


if __name__ == "__main__":
    unittest.main()
