import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from autonomous_cli import build_local_supervisor, check_local_model_available


class AutonomousCliTests(unittest.TestCase):
    def test_local_model_preflight_checks_tags_without_inference(self):
        opener = MagicMock()
        response = opener.return_value.__enter__.return_value
        response.read.return_value = b'{"models":[{"name":"qwen2.5:0.5b"}]}'
        check_local_model_available(
            "http://127.0.0.1:11434", "qwen2.5:0.5b", opener=opener
        )
        opener.assert_called_once()
        self.assertIn("/api/tags", opener.call_args.args[0].full_url)

    def test_remote_endpoint_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "loopback"):
            check_local_model_available(
                "https://example.com:11434", "qwen2.5:0.5b", opener=Mock()
            )

    def test_missing_model_is_not_downloaded_or_installed(self):
        opener = MagicMock()
        opener.return_value.__enter__.return_value.read.return_value = (
            b'{"models":[{"name":"another-model"}]}'
        )
        with self.assertRaisesRegex(RuntimeError, "not present"):
            check_local_model_available(
                "http://127.0.0.1:11434", "qwen2.5:0.5b", opener=opener
            )

    def test_local_supervisor_uses_only_local_free_provider_and_approval_gates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            supervisor, routed, journal = build_local_supervisor(
                memory_db=root / "memory.sqlite3",
                task_db=root / "tasks.sqlite3",
            )
            tools = {item["name"]: item for item in supervisor.registry.describe()}
            self.assertIn("memory.recall", tools)
            self.assertIn("memory.remember", tools)
            self.assertTrue(tools["memory.remember"]["approval_required"])
            self.assertTrue(tools["research.search"]["approval_required"])
            self.assertTrue((root / "memory.sqlite3").exists())
            self.assertTrue((root / "tasks.sqlite3").exists())
            self.assertIs(supervisor.journal, journal)
            self.assertTrue(callable(routed.chat))


if __name__ == "__main__":
    unittest.main()
