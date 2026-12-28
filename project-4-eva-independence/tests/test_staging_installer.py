import hashlib
import re
import unittest
from pathlib import Path


class StagingInstallerIntegrityTests(unittest.TestCase):
    def test_pinned_source_blob_hashes_match_agent_files(self):
        project_root = Path(__file__).resolve().parents[1]
        installer = (project_root / "Install-EVA-Local-Bridge-Staging.ps1").read_text(encoding="utf-8")
        for filename in ("eva_local_bridge.py", "bridge_capabilities.py"):
            with self.subTest(filename=filename):
                match = re.search(
                    rf'Name = "{re.escape(filename)}"; BlobSha = "([a-f0-9]{{40}})"',
                    installer,
                )
                self.assertIsNotNone(match)
                data = (project_root / filename).read_bytes()
                blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
                actual = hashlib.sha1(blob).hexdigest()
                self.assertEqual(actual, match.group(1))

    def test_window_cleanup_installer_pins_match_reviewed_source_and_tests(self):
        project_root = Path(__file__).resolve().parents[1]
        main_installer = (project_root / "Install-EVA-Local-Bridge-Staging.ps1").read_text(encoding="utf-8")
        cleanup_installer = (project_root / "Install-EVA-ChatGPT-Window-Cleanup-Staging.ps1").read_text(encoding="utf-8")

        main_commit = re.search(r'\$SourceCommit = "([a-f0-9]{40})"', main_installer)
        cleanup_commit = re.search(r'\$SourceCommit = "([a-f0-9]{40})"', cleanup_installer)
        self.assertIsNotNone(main_commit)
        self.assertIsNotNone(cleanup_commit)
        self.assertEqual(main_commit.group(1), cleanup_commit.group(1))

        source_pin = re.search(r'\$SourceBlobSha = "([a-f0-9]{40})"', cleanup_installer)
        test_pin = re.search(r'\$TestBlobSha = "([a-f0-9]{40})"', cleanup_installer)
        self.assertIsNotNone(source_pin)
        self.assertIsNotNone(test_pin)

        for filename, pin in (
            ("bridge_capabilities.py", source_pin.group(1)),
            ("tests/test_bridge_capabilities.py", test_pin.group(1)),
        ):
            with self.subTest(filename=filename):
                data = (project_root / filename).read_bytes()
                blob = b"blob " + str(len(data)).encode("ascii") + b"\\0" + data
                self.assertEqual(hashlib.sha1(blob).hexdigest(), pin)


if __name__ == "__main__":
    unittest.main()
