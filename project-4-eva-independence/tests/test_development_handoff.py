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

    def test_rejects_naive_clock(self):
        with self.assertRaisesRegex(HandoffError, "timestamp_must_be_timezone_aware"):
            build_handoff_event(self.task(), now=dt.datetime(2026, 12, 24, 12))

    def test_rejects_boolean_and_out_of_range_completed_steps(self):
        for value in (True, False, -1, 1001, 1.5):
            with self.subTest(completed_steps=value):
                task = self.task()
                task["completed_steps"] = value
                with self.assertRaisesRegex(HandoffError, "invalid_completed_steps"):
                    build_handoff_event(task)

    def test_normalizes_offset_clock_to_utc_before_expiry(self):
        now = dt.datetime.fromisoformat("2026-12-24T14:00:00+02:00")
        event = build_handoff_event(self.task(), now=now)
        self.assertEqual(event["created_at"], "2026-12-24T12:00:00+00:00")
        self.assertEqual(event["expires_at"], "2026-12-25T12:00:00+00:00")

    def test_same_task_id_with_changed_payload_is_rejected_as_collision(self):
        with tempfile.TemporaryDirectory() as temp:
            outbox = Path(temp)
            enqueue_handoff(self.task(), outbox)
            changed = self.task()
            changed["summary"] = "Different completion summary"
            with self.assertRaisesRegex(HandoffError, "event_id_collision"):
                enqueue_handoff(changed, outbox)
            self.assertEqual(len(list(outbox.glob("*.json"))), 1)


if __name__ == "__main__":
    unittest.main()
