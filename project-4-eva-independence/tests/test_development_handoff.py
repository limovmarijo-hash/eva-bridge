import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from development_handoff import HandoffError, build_handoff_event, enqueue_handoff


class DevelopmentHandoffTests(unittest.TestCase):
    def task(self):
        return {
            "task_id": "task-123",
            "objective": "Add a regression test",
            "summary": "Regression test passed",
            "status": "completed",
            "completed_steps": 1,
        }

    def test_builds_compact_expiring_event(self):
        now = dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc)
        event = build_handoff_event(self.task(), now=now)
        self.assertEqual(event["event_type"], "eva.task.completed")
        self.assertEqual(event["task"]["task_id"], "task-123")
        self.assertEqual(event["expires_at"], "2026-12-25T12:00:00+00:00")
        self.assertEqual(set(event["task"]), {
            "task_id", "objective", "summary", "status", "completed_steps"
        })

    def test_rejects_secret_like_content(self):
        task = self.task()
        task["summary"] = "api_key=ghp_abcdefghijklmnopqrstuvwxyz"
        with self.assertRaisesRegex(HandoffError, "sensitive_content_rejected"):
            build_handoff_event(task)

    def test_rejects_unexpected_fields_and_noncompleted_tasks(self):
        task = self.task()
        task["raw_tool_output"] = "private"
        with self.assertRaisesRegex(HandoffError, "invalid_task_metadata"):
            build_handoff_event(task)
        task = self.task()
        task["status"] = "failed"
        with self.assertRaisesRegex(HandoffError, "task_not_completed"):
            build_handoff_event(task)

    def test_outbox_filters_runtime_results_and_unapproved_fields(self):
        task = self.task()
        task["results"] = [{"tool": "memory.recall", "result": "private memory content"}]
        task["raw_tool_output"] = "must not be forwarded"
        with tempfile.TemporaryDirectory() as temp:
            event_id = enqueue_handoff(task, Path(temp))
            event_path = Path(temp) / (event_id + ".json")
            event_text = event_path.read_text(encoding="utf-8")
            event = json.loads(event_text)
        self.assertEqual(event["task"]["task_id"], "task-123")
        self.assertNotIn("results", event["task"])
        self.assertNotIn("raw_tool_output", event["task"])
        self.assertNotIn("private memory content", event_text)

    def test_outbox_truncates_long_objective_only_in_handoff_copy(self):
        task = self.task()
        task["objective"] = "A" * 550
        with tempfile.TemporaryDirectory() as temp:
            event_id = enqueue_handoff(task, Path(temp))
            event = json.loads((Path(temp) / (event_id + ".json")).read_text(encoding="utf-8"))
        self.assertEqual(len(event["task"]["objective"]), 500)
        self.assertTrue(event["task"]["objective"].endswith("..."))
        self.assertEqual(task["objective"], "A" * 550)

    def test_outbox_is_idempotent_for_same_task(self):
        with tempfile.TemporaryDirectory() as temp:
            first = enqueue_handoff(self.task(), Path(temp))
            second = enqueue_handoff(self.task(), Path(temp))
            self.assertEqual(first, second)
            self.assertEqual(len(list(Path(temp).glob("*.json"))), 1)

    def test_rejects_naive_clock(self):
        with self.assertRaisesRegex(HandoffError, "timestamp_must_be_timezone_aware"):
            build_handoff_event(self.task(), now=dt.datetime(2026, 12, 24, 12))


if __name__ == "__main__":
    unittest.main()
