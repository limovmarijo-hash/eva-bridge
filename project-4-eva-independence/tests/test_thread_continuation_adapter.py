import datetime as dt
import hashlib
import json
import tempfile
import unittest
import uuid
from pathlib import Path

from thread_continuation_adapter import (
    ThreadContinuationError,
    build_existing_thread_task,
    validate_existing_thread_result,
)
from thread_identity_state import save_confirmed_thread_state
from eva_local_bridge import validate_task
from unittest.mock import patch


class ThreadContinuationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 12, 29, 6, 0, tzinfo=dt.timezone.utc)
        self.thread_id = "0123456789abcdef0123456789abcdef"
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.state_path = Path(self.root.name) / "state" / "thread.json"
        response = "A confirmed response from the existing conversation."
        receipt = {
            "schema_version": 1,
            "status": "response_received",
            "thread_id": self.thread_id,
            "event_id": "a" * 32,
            "correlation_id": str(uuid.uuid4()),
            "response_text": response,
            "response_sha256": hashlib.sha256(response.encode("utf-8")).hexdigest(),
            "response_received_at": self.now.isoformat().replace("+00:00", "Z"),
        }
        save_confirmed_thread_state(
            self.state_path, thread_id=self.thread_id, receipt=receipt, now=self.now
        )

    def valid_result(self):
        return {
            "action": "continue_existing_chatgpt_thread_and_send",
            "expected_thread_id": self.thread_id,
            "thread_id": self.thread_id,
            "same_thread": True,
            "completed": True,
            "enter_sent_after_text": True,
            "input_events_sent": 2,
            "target_hwnd": 1444488,
            "foreground_before_action": 1444488,
            "foreground_after_action": 1444488,
        }

    def test_builds_short_lived_task_from_saved_thread_identity(self):
        task = build_existing_thread_task(
            self.state_path, " Nastavi isti razgovor. ", now=self.now,
            task_id="b" * 32,
        )
        self.assertEqual(task["schema_version"], 2)
        self.assertEqual(task["task_id"], "b" * 32)
        self.assertEqual(task["operation"], "desktop_action")
        self.assertEqual(task["parameters"], {
            "action": "continue_existing_chatgpt_thread_and_send",
            "text": "Nastavi isti razgovor.",
            "expected_thread_id": self.thread_id,
        })
        created = dt.datetime.fromisoformat(task["created_at"].replace("Z", "+00:00"))
        expires = dt.datetime.fromisoformat(task["expires_at"].replace("Z", "+00:00"))
        self.assertEqual(expires - created, dt.timedelta(minutes=5))

    def test_built_task_passes_real_local_bridge_schema_validation(self):
        task = build_existing_thread_task(
            self.state_path, "Nastavi isti razgovor.", now=self.now,
            task_id="c" * 32,
        )
        # The Bridge validator uses its own clock; freeze it at task creation
        # so this test isolates the cross-module schema contract, not expiry.
        with patch("eva_local_bridge.utc_now", return_value=self.now):
            accepted = validate_task(json.dumps(task, ensure_ascii=False))
        self.assertEqual(accepted, task)
        self.assertEqual(
            accepted["parameters"]["action"],
            "continue_existing_chatgpt_thread_and_send",
        )
        self.assertEqual(
            accepted["parameters"]["expected_thread_id"], self.thread_id,
        )

    def test_missing_state_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "thread_state_missing"):
            build_existing_thread_task(
                self.state_path.with_name("missing.json"), "Nastavi.", now=self.now
            )

    def test_stale_state_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "thread_state_stale"):
            build_existing_thread_task(
                self.state_path, "Nastavi.", now=self.now + dt.timedelta(days=8)
            )

    def test_invalid_or_sensitive_text_is_rejected(self):
        for value in ("", "   ", "password=not-for-sharing", "x" * 1001):
            with self.subTest(value=value[:24]):
                with self.assertRaises(ThreadContinuationError):
                    build_existing_thread_task(self.state_path, value, now=self.now)

    def test_invalid_task_id_is_rejected(self):
        with self.assertRaisesRegex(ThreadContinuationError, "continuation_task_id_invalid"):
            build_existing_thread_task(
                self.state_path, "Nastavi.", now=self.now, task_id="../unsafe"
            )

    def test_explicitly_empty_task_id_is_rejected(self):
        with self.assertRaisesRegex(ThreadContinuationError, "continuation_task_id_invalid"):
            build_existing_thread_task(
                self.state_path, "Nastavi.", now=self.now, task_id=""
            )

    def test_result_requires_same_thread_and_same_foreground_window(self):
        accepted = validate_existing_thread_result(
            self.valid_result(), expected_thread_id=self.thread_id
        )
        self.assertEqual(accepted["status"], "same_thread_send_confirmed")
        self.assertEqual(accepted["thread_id"], self.thread_id)

    def test_result_rejects_mismatched_thread(self):
        result = self.valid_result()
        result["thread_id"] = "f" * 32
        with self.assertRaisesRegex(ThreadContinuationError, "continuation_thread_identity_mismatch"):
            validate_existing_thread_result(result, expected_thread_id=self.thread_id)

    def test_result_rejects_new_window_or_foreground_change(self):
        result = self.valid_result()
        result["foreground_after_action"] = 1444499
        with self.assertRaisesRegex(ThreadContinuationError, "continuation_window_identity_mismatch"):
            validate_existing_thread_result(result, expected_thread_id=self.thread_id)

    def test_result_rejects_unconfirmed_enter(self):
        result = self.valid_result()
        result["enter_sent_after_text"] = False
        with self.assertRaisesRegex(ThreadContinuationError, "continuation_send_not_confirmed"):
            validate_existing_thread_result(result, expected_thread_id=self.thread_id)


if __name__ == "__main__":
    unittest.main()
