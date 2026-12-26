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

    def test_outbox_is_idempotent_for_same_task(self):
        with tempfile.TemporaryDirectory() as temp:
            first = enqueue_handoff(self.task(), Path(temp))
            second = enqueue_handoff(self.task(), Path(temp))
            self.assertEqual(first, second)
            self.assertEqual(len(list(Path(temp).glob("*.json"))), 1)

    def test_completed_event_id_matches_2026_12_25_recall_event(self):
        # The event ID is derived only from the durable task ID, not its timestamp.
        task = {
            "task_id": "task_80ae8edb190244abb911f2a612bf8685",
            "objective": "Perform one bounded validation task for Project 4.",
            "summary": "Completed a read-only Project 4 memory recall validation.",
            "status": "completed",
            "completed_steps": 1,
        }
        first = build_handoff_event(
            task, now=dt.datetime(2026, 12, 25, 20, 35, 13, tzinfo=dt.timezone.utc)
        )
        later = build_handoff_event(
            task, now=dt.datetime(2026, 12, 26, 20, 35, 13, tzinfo=dt.timezone.utc)
        )
        self.assertEqual(first["event_id"], "98876e930fa2c937b7dea7456f6e4d6b")
        self.assertEqual(later["event_id"], first["event_id"])
        self.assertEqual(first["task"]["completed_steps"], 1)
        self.assertEqual(set(first), {
            "schema_version", "event_id", "event_type", "created_at",
            "expires_at", "task", "source"
        })

    def test_rejects_naive_clock(self):
        with self.assertRaisesRegex(HandoffError, "timestamp_must_be_timezone_aware"):
            build_handoff_event(self.task(), now=dt.datetime(2026, 12, 24, 12))


if __name__ == "__main__":
    unittest.main()
