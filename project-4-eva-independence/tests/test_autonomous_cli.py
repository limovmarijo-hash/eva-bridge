import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from autonomous_cli import approve_and_resume_task, build_local_supervisor, check_local_model_available
from eva_agent import ModelTaskPlanner, TaskJournal, TaskSupervisor, ToolRegistry, ToolSpec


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



    def test_explicit_approval_resumes_one_pending_step(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = TaskJournal(Path(temp) / "tasks.sqlite3")
            registry = ToolRegistry()
            calls = []
            registry.register(ToolSpec(
                name="public.fetch", description="Fetch an approved public resource.",
                handler=lambda args: calls.append(args["url"]) or {"fetched": True},
                required_arguments=frozenset({"url"}),
                allowed_arguments=frozenset({"url"}),
                permission="external",
                approval_required=True,
            ))
            model = Mock()
            model.chat.return_value = (
                '{"summary":"Fetch one source","steps":[{"tool":"public.fetch",'
                '"arguments":{"url":"https://example.org/public"},"reason":"approved test"}]}'
            )
            supervisor = TaskSupervisor(ModelTaskPlanner(model, registry), registry, journal)
            plan = supervisor.plan("Fetch a public source")
            blocked = supervisor.run_read_only(plan)
            self.assertEqual(blocked["status"], "approval_required")
            resumed = approve_and_resume_task(
                supervisor, journal, plan.task_id, 0,
                "User approved this specific public fetch.",
            )
            self.assertEqual(resumed["resumed_task"]["status"], "completed")
            self.assertEqual(calls, ["https://example.org/public"])
            self.assertEqual(
                journal.audit_events(plan.task_id)[-1]["payload"]["approval"]["approved_by"],
                "user",
            )

if __name__ == "__main__":
    unittest.main()
