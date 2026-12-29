import hashlib
import re
import unittest
from pathlib import Path


class StagingInstallerIntegrityTests(unittest.TestCase):
    def test_pinned_source_blob_hashes_match_agent_files(self):
        project_root = Path(__file__).resolve().parents[1]
        installer = (project_root / "Install-EVA-Local-Bridge-Staging.ps1").read_text(encoding="utf-8")
        for filename in ("eva_local_bridge.py", "bridge_capabilities.py", "response_temp_file.py"):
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


if __name__ == "__main__":
    unittest.main()
