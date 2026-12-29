from __future__ import annotations

import datetime as dt
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import uuid

from staging_bridge_task_relay import StagingBridgeTaskRelay, RelayProtocolError
from thread_continuation_relay import (
    ThreadContinuationRelayError,
    build_existing_thread_task,
    dispatch_existing_thread_task,
    submit_existing_thread_task,
    wait_for_existing_thread_result,
)
from thread_identity_state import save_confirmed_thread_state

THREAD_ID = "0123456789abcdef0123456789abcdef"


class MemoryGit:
    def __init__(self):
        self.files = {}
        self.writes = []

    def read(self, branch, path):
        return self.files.get((branch, path))

    def create(self, branch, path, payload):
        key = (branch, path)
        if key in self.files:
            raise FileExistsError(path)
        self.files[key] = payload
        self.writes.append(key)


class ThreadContinuationRelayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.state_path = self.root / "thread-identity.json"
        self.now = dt.datetime.now(dt.timezone.utc)
        self._save_state(self.now)
        self.git = MemoryGit()
        self.relay = StagingBridgeTaskRelay(
            request_branch="requests-v2",
            result_branch="results-v2",
            read_file=self.git.read,
            create_file=self.git.create,
            now=lambda: self.now,
        )
        self.task_id = "b" * 32

    def _save_state(self, now):
        response_text = "Potvrđeni odgovor za relay test."
        receipt = {
            "schema_version": 1,
            "event_id": "a" * 32,
            "thread_id": THREAD_ID,
            "correlation_id": str(uuid.uuid4()),
            "status": "response_received",
            "response_received_at": now.isoformat().replace("+00:00", "Z"),
            "response_sha256": hashlib.sha256(response_text.encode("utf-8")).hexdigest(),
            "response_text": response_text,
        }
        save_confirmed_thread_state(
            self.state_path, thread_id=THREAD_ID, receipt=receipt, now=now
        )

    def task(self, **overrides):
        value = build_existing_thread_task(
            self.state_path,
            "Nastavi u potvrđenom razgovoru.",
            task_id=self.task_id,
            now=self.now,
        )
        value.update(overrides)
        return value

    def result(self, **overrides):
        value = {
            "schema_version": 1,
            "task_id": self.task_id,
            "operation": "desktop_action",
            "status": "success",
            "completed_at": (self.now + dt.timedelta(seconds=1)).isoformat(),
            "result": {"sent": True, "thread_id": THREAD_ID},
        }
        value.update(overrides)
        return json.dumps(value)

    def test_builds_v2_desktop_task_from_confirmed_thread_state(self):
        task = self.task()
        self.assertEqual(task["schema_version"], 2)
        self.assertEqual(task["operation"], "desktop_action")
        self.assertEqual(task["parameters"], {
            "action": "continue_existing_chatgpt_thread_and_send",
            "text": "Nastavi u potvrđenom razgovoru.",
            "expected_thread_id": THREAD_ID,
        })

    def test_submits_only_to_isolated_v2_queue(self):
        receipt = submit_existing_thread_task(self.relay, self.task())
        self.assertEqual(receipt["status"], "queued")
        self.assertEqual(
            self.git.writes,
            [("requests-v2", f"tasks/{self.task_id}.json")],
        )
        self.assertNotIn(("requests", f"tasks/{self.task_id}.json"), self.git.files)
        self.assertNotIn(("results", f"tasks/{self.task_id}.json"), self.git.files)

    def test_identical_task_retry_is_idempotent(self):
        first = submit_existing_thread_task(self.relay, self.task())
        second = submit_existing_thread_task(self.relay, self.task())
        self.assertEqual(first, second)
        self.assertEqual(len(self.git.writes), 1)

    def test_conflicting_task_id_is_rejected_without_overwrite(self):
        submit_existing_thread_task(self.relay, self.task())
        changed = self.task()
        changed["parameters"] = dict(changed["parameters"], text="Different task text.")
        with self.assertRaisesRegex(RelayProtocolError, "task_id_conflict"):
            submit_existing_thread_task(self.relay, changed)
        self.assertEqual(len(self.git.writes), 1)

    def test_missing_or_stale_thread_state_fails_before_queue_write(self):
        missing = self.root / "missing.json"
        with self.assertRaisesRegex(ValueError, "thread_state_missing"):
            build_existing_thread_task(missing, "Test.", now=self.now)
        self.assertEqual(self.git.writes, [])
        state = json.loads(self.state_path.read_text(encoding="utf-8"))
        state["confirmed_at"] = (self.now - dt.timedelta(days=8)).isoformat().replace("+00:00", "Z")
        self.state_path.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "thread_state_stale"):
            build_existing_thread_task(self.state_path, "Test.", now=self.now)
        self.assertEqual(self.git.writes, [])

    def test_rejects_wrong_action_and_invalid_task_ttl(self):
        task = self.task()
        task["parameters"] = dict(task["parameters"], action="open_new_chatgpt_window_and_send")
        with self.assertRaisesRegex(ThreadContinuationRelayError, "existing_thread_action_required"):
            submit_existing_thread_task(self.relay, task)
        with self.assertRaisesRegex(ThreadContinuationRelayError, "invalid_task_ttl"):
            build_existing_thread_task(self.state_path, "Test.", ttl_seconds=0, now=self.now)
        self.assertEqual(self.git.writes, [])

    def test_rejects_relay_not_configured_for_exact_v2_branches(self):
        other = StagingBridgeTaskRelay(
            request_branch="requests-staging",
            result_branch="results-staging",
            read_file=self.git.read,
            create_file=self.git.create,
            now=lambda: self.now,
        )
        with self.assertRaisesRegex(ThreadContinuationRelayError, "requests_v2_results_v2"):
            submit_existing_thread_task(other, self.task())
        self.assertEqual(self.git.writes, [])

    def test_wait_returns_timeout_without_claiming_completion(self):
        submission = submit_existing_thread_task(self.relay, self.task())
        result = wait_for_existing_thread_result(
            self.relay, submission, timeout_seconds=0
        )
        self.assertEqual(result, {"status": "timeout", "task_id": self.task_id})

    def test_wait_returns_expired_as_distinct_terminal_state(self):
        task = build_existing_thread_task(
            self.state_path, "Test.", task_id=self.task_id,
            ttl_seconds=1, now=self.now,
        )
        submission = submit_existing_thread_task(self.relay, task)
        self.now = self.now + dt.timedelta(seconds=2)
        result = wait_for_existing_thread_result(
            self.relay, submission, timeout_seconds=0
        )
        self.assertEqual(result, {"status": "expired", "task_id": self.task_id})

    def test_wait_propagates_bridge_error_without_calling_it_success(self):
        submission = submit_existing_thread_task(self.relay, self.task())
        error = {
            "schema_version": 1, "task_id": self.task_id,
            "operation": "rejected_or_failed", "status": "error",
            "completed_at": (self.now + dt.timedelta(seconds=1)).isoformat(),
            "error_code": "desktop_action_failed",
        }
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = json.dumps(error)
        result = wait_for_existing_thread_result(self.relay, submission, timeout_seconds=0)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error_code"], "desktop_action_failed")

    def test_dispatch_returns_only_correlated_bridge_confirmed_success(self):
        real_relay = self.relay
        test_case = self

        class CompletingRelay:
            request_branch = real_relay.request_branch
            result_branch = real_relay.result_branch

            def submit(self, task):
                receipt = real_relay.submit(task)
                test_case.git.files[("results-v2", f"results/{task['task_id']}.json")] = (
                    test_case.result(task_id=task["task_id"])
                )
                return receipt

            def wait_for_result(self, task_id, **kwargs):
                return real_relay.wait_for_result(task_id, **kwargs)

        result = dispatch_existing_thread_task(
            CompletingRelay(), self.state_path,
            "Nastavi u potvrđenom razgovoru.",
            task_id=self.task_id, now=self.now, timeout_seconds=0,
        )
        self.assertEqual(result["submission_status"], "queued")
        self.assertEqual(result["result"]["status"], "success")
        self.assertEqual(result["result"]["operation"], "desktop_action")
        self.assertEqual(result["task_id"], self.task_id)

    def test_task_id_mismatch_is_rejected(self):
        class MismatchedRelay:
            request_branch = "requests-v2"
            result_branch = "results-v2"

            def submit(self, task):
                raise AssertionError("submit must not be called by the result reader")

            def wait_for_result(self, task_id, **kwargs):
                return {
                    "status": "success",
                    "task_id": "c" * 32,
                    "operation": "desktop_action",
                    "result": {},
                }

        with self.assertRaisesRegex(ThreadContinuationRelayError, "result_task_id_mismatch"):
            wait_for_existing_thread_result(
                MismatchedRelay(), {"status": "queued", "task_id": self.task_id},
                timeout_seconds=0,
            )


if __name__ == "__main__":
    unittest.main()
