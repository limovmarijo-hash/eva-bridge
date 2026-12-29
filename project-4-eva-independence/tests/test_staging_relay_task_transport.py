import datetime as dt
import json
import unittest

from staging_relay_task_transport import (
    REQUEST_BRANCH, RESULT_BRANCH, RelayConflict, RelayTransportError,
    StagingRelayTaskTransport,
)


class FakeBackend:
    def __init__(self):
        self.files = {}
        self.writes = []

    def create_immutable_file(self, branch, path, content):
        self.writes.append((branch, path, content))
        key = (branch, path)
        if key in self.files:
            if self.files[key] != content:
                raise RelayConflict("relay_immutable_task_conflict")
            return "identical"
        self.files[key] = content
        return "created"

    def read_file(self, branch, path):
        return self.files.get((branch, path))


class StagingRelayTaskTransportTests(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 12, 29, 7, 0, tzinfo=dt.timezone.utc)
        self.task_id = "a" * 32
        self.thread_id = "0123456789abcdef0123456789abcdef"
        self.task = {
            "schema_version": 2,
            "task_id": self.task_id,
            "created_at": self.now.isoformat().replace("+00:00", "Z"),
            "expires_at": (self.now + dt.timedelta(minutes=5)).isoformat().replace("+00:00", "Z"),
            "operation": "desktop_action",
            "parameters": {
                "action": "continue_existing_chatgpt_thread_and_send",
                "text": "Nastavi postojeći razgovor.",
                "expected_thread_id": self.thread_id,
            },
        }
        self.backend = FakeBackend()
        self.transport = StagingRelayTaskTransport(self.backend)

    def test_only_staging_branches_are_used_and_publish_means_queued(self):
        result = self.transport.publish_existing_thread_task(self.task, now=self.now)
        self.assertEqual(result["status"], "queued")
        self.assertEqual(self.backend.writes[0][0], REQUEST_BRANCH)
        self.assertEqual(REQUEST_BRANCH, "requests-v2")
        self.assertEqual(RESULT_BRANCH, "results-v2")
        self.assertNotIn("requests", [item[0] for item in self.backend.writes])
        self.assertNotIn("results", [item[0] for item in self.backend.writes])

    def test_identical_republication_is_idempotent(self):
        first = self.transport.publish_existing_thread_task(self.task, now=self.now)
        second = self.transport.publish_existing_thread_task(self.task, now=self.now)
        self.assertEqual(first["publication"], "created")
        self.assertEqual(second["publication"], "identical")

    def test_conflicting_task_id_is_rejected(self):
        self.transport.publish_existing_thread_task(self.task, now=self.now)
        changed = dict(self.task)
        changed["parameters"] = dict(self.task["parameters"], text="Different payload")
        self.backend.create_immutable_file = lambda branch, path, content: (
            (_ for _ in ()).throw(RelayConflict("relay_immutable_task_conflict"))
            if (branch, path) in self.backend.files and self.backend.files[(branch, path)] != content
            else "created"
        )
        with self.assertRaises(RelayConflict):
            self.transport.publish_existing_thread_task(changed, now=self.now)

    def test_expired_or_overlong_task_is_rejected_before_write(self):
        expired = dict(self.task, expires_at=(self.now - dt.timedelta(seconds=1)).isoformat())
        with self.assertRaisesRegex(RelayTransportError, "transport_task_expired_or_future"):
            self.transport.publish_existing_thread_task(expired, now=self.now)
        overlong = dict(self.task, expires_at=(self.now + dt.timedelta(minutes=6)).isoformat())
        with self.assertRaisesRegex(RelayTransportError, "transport_task_lifetime_invalid"):
            self.transport.publish_existing_thread_task(overlong, now=self.now)
        self.assertEqual(self.backend.writes, [])

    def test_invalid_operation_or_thread_identity_is_rejected(self):
        bad = dict(self.task, operation="powershell_exec")
        with self.assertRaises(RelayTransportError):
            self.transport.publish_existing_thread_task(bad, now=self.now)
        params = dict(self.task["parameters"], expected_thread_id="not-a-thread")
        with self.assertRaises(RelayTransportError):
            self.transport.publish_existing_thread_task(dict(self.task, parameters=params), now=self.now)
        self.assertEqual(self.backend.writes, [])

    def test_missing_result_is_pending_not_success(self):
        self.assertEqual(
            self.transport.read_task_result(self.task_id, now=self.now),
            {"status": "pending", "task_id": self.task_id},
        )

    def test_success_result_is_correlated_and_returned_as_completed(self):
        payload = {
            "schema_version": 1, "task_id": self.task_id,
            "operation": "desktop_action", "status": "success",
            "completed_at": self.now.isoformat(),
            "result": {"completed": True, "thread_id": self.thread_id},
        }
        self.backend.files[(RESULT_BRANCH, f"results/{self.task_id}.json")] = json.dumps(payload).encode()
        result = self.transport.read_task_result(self.task_id, now=self.now)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["result"]["thread_id"], self.thread_id)

    def test_error_result_is_terminal_failure_not_success(self):
        payload = {
            "schema_version": 1, "task_id": self.task_id,
            "operation": "rejected_or_failed", "status": "error",
            "completed_at": self.now.isoformat(), "error_code": "task_expired",
        }
        self.backend.files[(RESULT_BRANCH, f"results/{self.task_id}.json")] = json.dumps(payload).encode()
        self.assertEqual(
            self.transport.read_task_result(self.task_id, now=self.now),
            {"status": "failed", "task_id": self.task_id, "error_code": "task_expired"},
        )

    def test_mismatched_task_id_and_malformed_result_fail_closed(self):
        payload = {
            "schema_version": 1, "task_id": "b" * 32,
            "operation": "desktop_action", "status": "success",
            "completed_at": self.now.isoformat(), "result": {},
        }
        self.backend.files[(RESULT_BRANCH, f"results/{self.task_id}.json")] = json.dumps(payload).encode()
        with self.assertRaisesRegex(RelayTransportError, "transport_result_correlation_mismatch"):
            self.transport.read_task_result(self.task_id, now=self.now)

    def test_invalid_task_id_never_reaches_backend(self):
        with self.assertRaises(RelayTransportError):
            self.transport.read_task_result("../escape", now=self.now)
        self.assertEqual(self.backend.writes, [])


if __name__ == "__main__":
    unittest.main()
