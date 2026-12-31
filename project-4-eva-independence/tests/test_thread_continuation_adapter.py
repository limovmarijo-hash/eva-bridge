from __future__ import annotations

import datetime as dt
import hashlib
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import Mock

from thread_continuation_adapter import (
    CONTINUATION_ACTION,
    ThreadContinuationDispatchError,
    build_continuation_parameters,
    dispatch_existing_thread_continuation,
)
from thread_identity_state import (
    ThreadIdentityStateError,
    load_confirmed_thread_state,
    save_confirmed_thread_state,
)


class ThreadContinuationAdapterTests(unittest.TestCase):
    THREAD_ID = "0123456789abcdef0123456789abcdef"

    def make_receipt(self, *, now: dt.datetime | None = None) -> dict[str, str | int]:
        current = now or dt.datetime.now(dt.timezone.utc)
        response_text = "Potvrđeni odgovor za test."
        return {
            "schema_version": 1,
            "event_id": "a" * 32,
            "thread_id": self.THREAD_ID,
            "correlation_id": str(uuid.uuid4()),
            "status": "response_received",
            "response_received_at": current.isoformat().replace("+00:00", "Z"),
            "response_sha256": hashlib.sha256(response_text.encode("utf-8")).hexdigest(),
            "response_text": response_text,
        }

    def save_state(self, path: Path, *, now: dt.datetime | None = None) -> None:
        current = now or dt.datetime.now(dt.timezone.utc)
        save_confirmed_thread_state(
            path,
            thread_id=self.THREAD_ID,
            receipt=self.make_receipt(now=current),
            now=current,
        )

    def test_builds_exact_action_from_independently_saved_thread_state(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread-identity.json"
            now = dt.datetime.now(dt.timezone.utc)
            self.save_state(path, now=now)

            parameters = build_continuation_parameters(
                path, "Nastavi rad u ovom razgovoru.", now=now
            )

            self.assertEqual(parameters, {
                "action": CONTINUATION_ACTION,
                "text": "Nastavi rad u ovom razgovoru.",
                "expected_thread_id": self.THREAD_ID,
            })

    def test_dispatches_only_the_existing_thread_desktop_action(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread-identity.json"
            now = dt.datetime.now(dt.timezone.utc)
            self.save_state(path, now=now)
            dispatcher = Mock(return_value={"status": "queued", "task_id": "b" * 32})

            result = dispatch_existing_thread_continuation(
                path, "Nastavi u istom razgovoru.", dispatcher, now=now
            )

            dispatcher.assert_called_once_with("desktop_action", {
                "action": CONTINUATION_ACTION,
                "text": "Nastavi u istom razgovoru.",
                "expected_thread_id": self.THREAD_ID,
            })
            self.assertEqual(result["status"], "queued")
            self.assertEqual(dispatcher.call_count, 1)

    def test_missing_state_fails_before_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            dispatcher = Mock()
            with self.assertRaisesRegex(ThreadIdentityStateError, "thread_state_missing"):
                dispatch_existing_thread_continuation(
                    Path(temp) / "missing.json", "Test.", dispatcher
                )
            dispatcher.assert_not_called()

    def test_stale_state_fails_before_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread-identity.json"
            saved_at = dt.datetime.now(dt.timezone.utc)
            self.save_state(path, now=saved_at)
            dispatcher = Mock()
            later = saved_at + dt.timedelta(days=8)

            with self.assertRaisesRegex(ThreadIdentityStateError, "thread_state_stale"):
                dispatch_existing_thread_continuation(
                    path, "Test.", dispatcher, now=later
                )
            dispatcher.assert_not_called()

    def test_invalid_state_fails_before_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread-identity.json"
            path.write_text('{"schema_version":1,"thread_id":"wrong"}', encoding="utf-8")
            dispatcher = Mock()
            with self.assertRaisesRegex(ThreadIdentityStateError, "thread_state_schema_mismatch"):
                dispatch_existing_thread_continuation(path, "Test.", dispatcher)
            dispatcher.assert_not_called()

    def test_invalid_text_fails_before_state_or_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            dispatcher = Mock()
            with self.assertRaisesRegex(ThreadContinuationDispatchError, "continuation_text_invalid"):
                dispatch_existing_thread_continuation(
                    Path(temp) / "missing.json", "   ", dispatcher
                )
            with self.assertRaisesRegex(ThreadContinuationDispatchError, "continuation_text_invalid"):
                build_continuation_parameters(
                    Path(temp) / "missing.json", "x" * 1001
                )
            dispatcher.assert_not_called()

    def test_dispatch_failure_propagates_without_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread-identity.json"
            now = dt.datetime.now(dt.timezone.utc)
            self.save_state(path, now=now)
            dispatcher = Mock(side_effect=RuntimeError("bridge unavailable"))

            with self.assertRaisesRegex(RuntimeError, "bridge unavailable"):
                dispatch_existing_thread_continuation(
                    path, "Test.", dispatcher, now=now
                )

            dispatcher.assert_called_once()
            self.assertEqual(dispatcher.call_args.args[1]["action"], CONTINUATION_ACTION)
            self.assertNotEqual(
                dispatcher.call_args.args[1]["action"],
                "open_new_chatgpt_window_and_send",
            )


if __name__ == "__main__":
    unittest.main()
