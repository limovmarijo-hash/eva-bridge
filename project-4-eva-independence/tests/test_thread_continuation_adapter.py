from __future__ import annotations

import datetime as dt
import json
import hashlib
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import Mock, patch

from thread_continuation_adapter import (
    CONTINUATION_ACTION,
    ThreadContinuationDispatchError,
    build_continuation_parameters,
    build_periodic_reactivation_task,
    dispatch_existing_thread_continuation,
    submit_periodic_reactivation,
)
from staging_bridge_task_relay import StagingBridgeTaskRelay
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


    def test_periodic_reactivation_task_is_deterministic_within_ten_minute_slot(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread-identity.json"
            slot_start = dt.datetime(2026, 12, 30, 0, 40, tzinfo=dt.timezone.utc)
            self.save_state(path, now=slot_start)

            first = build_periodic_reactivation_task(
                path, now=slot_start + dt.timedelta(minutes=1)
            )
            retry = build_periodic_reactivation_task(
                path, now=slot_start + dt.timedelta(minutes=9)
            )
            next_slot = build_periodic_reactivation_task(
                path, now=slot_start + dt.timedelta(minutes=10)
            )

            self.assertEqual(first, retry)
            self.assertNotEqual(first["task_id"], next_slot["task_id"])
            self.assertEqual(len(first["task_id"]), 32)
            self.assertEqual(first["operation"], "desktop_action")
            self.assertEqual(first["parameters"], {
                "action": CONTINUATION_ACTION,
                "text": (
                    "Nastavi samostalno raditi na Projektu 2 i Projektu 4 – Slobodna Eva. "
                    "Provjeri posljednje stanje, odaberi sljedeći siguran konkretan korak i nastavi. "
                    "Ne traži ništa od Marija i ne šalji povratni izvještaj Eve."
                ),
                "expected_thread_id": self.THREAD_ID,
            })
            self.assertEqual(first["created_at"], slot_start.isoformat())
            self.assertEqual(
                first["expires_at"],
                (slot_start + dt.timedelta(minutes=10)).isoformat(),
            )
            self.assertEqual(first["expires_at"], next_slot["created_at"])

    def test_periodic_reactivation_submits_once_and_never_polls_for_response(self):
        class SubmitOnlyRelay:
            def __init__(self):
                self.tasks = []

            def submit(self, task):
                self.tasks.append(task)
                return {"status": "queued", "task_id": task["task_id"]}

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread-identity.json"
            now = dt.datetime(2026, 12, 30, 0, 40, tzinfo=dt.timezone.utc)
            self.save_state(path, now=now)
            relay = SubmitOnlyRelay()

            receipt = submit_periodic_reactivation(path, relay, now=now)

            self.assertEqual(receipt["status"], "queued")
            self.assertEqual(len(relay.tasks), 1)
            self.assertEqual(relay.tasks[0]["parameters"]["expected_thread_id"], self.THREAD_ID)
            self.assertEqual(
                relay.tasks[0]["parameters"]["action"],
                CONTINUATION_ACTION,
            )
            self.assertFalse(hasattr(relay, "get_status"))


    def test_periodic_reactivation_task_passes_real_staging_relay_validation(self):
        class MemoryGit:
            def __init__(self):
                self.files = {}

            def read(self, branch, path):
                return self.files.get((branch, path))

            def create(self, branch, path, payload):
                key = (branch, path)
                if key in self.files:
                    raise FileExistsError(path)
                self.files[key] = payload

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread-identity.json"
            slot_start = dt.datetime(2026, 12, 30, 0, 40, tzinfo=dt.timezone.utc)
            now = slot_start + dt.timedelta(minutes=1)
            self.save_state(path, now=now)
            git = MemoryGit()
            relay = StagingBridgeTaskRelay(
                request_branch="requests-v2",
                result_branch="results-v2",
                read_file=git.read,
                create_file=git.create,
            )

            # The task deliberately expires at the next ten-minute boundary.
            # Freeze the Bridge validator clock so this test cannot cross that
            # boundary while the CI runner is executing it.
            with patch("eva_local_bridge.utc_now", return_value=now):
                receipt = submit_periodic_reactivation(path, relay, now=now)

            self.assertEqual(receipt["status"], "queued")
            task = json.loads(
                git.read("requests-v2", f"tasks/{receipt['task_id']}.json")
            )
            self.assertEqual(task["operation"], "desktop_action")
            self.assertEqual(task["parameters"]["action"], CONTINUATION_ACTION)
            self.assertEqual(
                task["parameters"]["expected_thread_id"], self.THREAD_ID
            )

    def test_periodic_reactivation_fails_closed_without_confirmed_thread_state(self):
        class SubmitOnlyRelay:
            def __init__(self):
                self.calls = 0

            def submit(self, task):
                self.calls += 1
                return {"status": "queued", "task_id": task["task_id"]}

        with tempfile.TemporaryDirectory() as temp:
            relay = SubmitOnlyRelay()
            with self.assertRaisesRegex(ThreadIdentityStateError, "thread_state_missing"):
                submit_periodic_reactivation(
                    Path(temp) / "missing.json",
                    relay,
                    now=dt.datetime(2026, 12, 30, 0, 40, tzinfo=dt.timezone.utc),
                )
            self.assertEqual(relay.calls, 0)

    def test_periodic_reactivation_rejects_non_utc_clock(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread-identity.json"
            now = dt.datetime(2026, 12, 30, 0, 40, tzinfo=dt.timezone.utc)
            self.save_state(path, now=now)
            with self.assertRaisesRegex(
                ThreadContinuationDispatchError, "reactivation_time_must_be_utc"
            ):
                build_periodic_reactivation_task(
                    path, now=dt.datetime(2026, 12, 30, 1, 40)
                )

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
