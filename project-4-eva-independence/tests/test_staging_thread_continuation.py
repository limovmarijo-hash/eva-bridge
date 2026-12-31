from __future__ import annotations

import datetime as dt
import hashlib
import json
import tempfile
import unittest
import uuid
from pathlib import Path

from staging_bridge_task_relay import RelayProtocolError, StagingBridgeTaskRelay
from staging_thread_continuation import TASK_TTL, submit_existing_thread_continuation
from thread_identity_state import save_confirmed_thread_state


class MemoryGit:
    def __init__(self):
        self.files = {}
        self.writes = []
        self.reads = []

    def read(self, branch, path):
        self.reads.append((branch, path))
        return self.files.get((branch, path))

    def create(self, branch, path, payload):
        key = (branch, path)
        if key in self.files:
            raise FileExistsError(path)
        self.files[key] = payload
        self.writes.append(key)


class StagingThreadContinuationTests(unittest.TestCase):
    THREAD_ID = "0123456789abcdef0123456789abcdef"
    TASK_ID = uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")

    def setUp(self):
        self.now = dt.datetime.now(dt.timezone.utc)
        self.git = MemoryGit()
        self.relay = StagingBridgeTaskRelay(
            request_branch="requests-v2",
            result_branch="results-v2",
            read_file=self.git.read,
            create_file=self.git.create,
            now=lambda: self.now,
        )

    def save_state(self, path, *, at=None):
        timestamp = at or self.now
        response = "Potvrđeni odgovor za staging test."
        receipt = {
            "schema_version": 1,
            "event_id": "b" * 32,
            "thread_id": self.THREAD_ID,
            "correlation_id": str(uuid.uuid4()),
            "status": "response_received",
            "response_received_at": timestamp.isoformat().replace("+00:00", "Z"),
            "response_sha256": hashlib.sha256(response.encode("utf-8")).hexdigest(),
            "response_text": response,
        }
        save_confirmed_thread_state(
            path, thread_id=self.THREAD_ID, receipt=receipt, now=timestamp
        )

    def submit(self, path, text="Nastavi u istom razgovoru."):
        return submit_existing_thread_continuation(
            path, text, self.relay, now=self.now,
            task_id_factory=lambda: self.TASK_ID,
        )

    def test_creates_exact_v2_desktop_task_only_on_staging_request_branch(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "thread-identity.json"
            self.save_state(state)

            receipt = self.submit(state)
            relative = f"tasks/{self.TASK_ID.hex}.json"
            reads_during_submit = list(self.git.reads)
            raw = self.git.read("requests-v2", relative)
            self.assertEqual(reads_during_submit, [("requests-v2", relative)])
            task = json.loads(raw)

            self.assertEqual(receipt, {
                "status": "queued",
                "task_id": self.TASK_ID.hex,
                "request_branch": "requests-v2",
                "result_branch": "results-v2",
            })
            self.assertEqual(set(task), {
                "schema_version", "task_id", "created_at", "expires_at",
                "operation", "parameters",
            })
            self.assertEqual(task["schema_version"], 2)
            self.assertEqual(task["operation"], "desktop_action")
            self.assertEqual(task["parameters"], {
                "action": "continue_existing_chatgpt_thread_and_send",
                "text": "Nastavi u istom razgovoru.",
                "expected_thread_id": self.THREAD_ID,
            })
            created = dt.datetime.fromisoformat(task["created_at"].replace("Z", "+00:00"))
            expires = dt.datetime.fromisoformat(task["expires_at"].replace("Z", "+00:00"))
            self.assertEqual(expires - created, TASK_TTL)
            self.assertEqual(self.git.writes, [("requests-v2", relative)])
            self.assertNotIn(("requests", relative), self.git.files)
            self.assertNotIn(("results", relative), self.git.files)

    def test_queued_is_not_reported_as_bridge_completion(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "thread-identity.json"
            self.save_state(state)
            receipt = self.submit(state)

            self.assertEqual(receipt["status"], "queued")
            self.assertNotIn("completed_at", receipt)
            self.assertNotIn("result", receipt)
            self.git.reads.clear()
            queued_status = self.relay.get_status(self.TASK_ID.hex)
            self.assertEqual(queued_status, {"status": "queued", "task_id": self.TASK_ID.hex})
            self.assertEqual(self.git.reads, [
                ("requests-v2", f"tasks/{self.TASK_ID.hex}.json"),
                ("results-v2", f"results/{self.TASK_ID.hex}.json"),
            ])

            result = {
                "schema_version": 1,
                "task_id": self.TASK_ID.hex,
                "operation": "desktop_action",
                "status": "success",
                "completed_at": (self.now + dt.timedelta(seconds=1)).isoformat(),
                "result": {"action": "continue_existing_chatgpt_thread_and_send"},
            }
            self.git.files[("results-v2", f"results/{self.TASK_ID.hex}.json")] = json.dumps(result)
            self.git.reads.clear()
            confirmed = self.relay.get_status(self.TASK_ID.hex)
            self.assertEqual(confirmed["status"], "success")
            self.assertEqual(confirmed["task_id"], self.TASK_ID.hex)
            self.assertEqual(self.git.reads, [
                ("requests-v2", f"tasks/{self.TASK_ID.hex}.json"),
                ("results-v2", f"results/{self.TASK_ID.hex}.json"),
            ])

    def test_missing_state_fails_before_any_relay_write(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, "thread_state_missing"):
                self.submit(Path(temp) / "missing.json")
            self.assertEqual(self.git.writes, [])

    def test_stale_state_fails_before_any_relay_write(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "thread-identity.json"
            self.save_state(state, at=self.now - dt.timedelta(days=8))
            with self.assertRaisesRegex(ValueError, "thread_state_stale"):
                self.submit(state)
            self.assertEqual(self.git.writes, [])

    def test_invalid_text_fails_before_any_relay_write(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "thread-identity.json"
            self.save_state(state)
            with self.assertRaisesRegex(ValueError, "continuation_text_invalid"):
                self.submit(state, "   ")
            with self.assertRaisesRegex(ValueError, "continuation_text_invalid"):
                self.submit(state, "x" * 1001)
            self.assertEqual(self.git.writes, [])

    def test_invalid_clock_or_task_id_fails_before_any_relay_write(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "thread-identity.json"
            self.save_state(state)
            with self.assertRaisesRegex(RelayProtocolError, "continuation_clock_invalid"):
                submit_existing_thread_continuation(
                    state, "Test.", self.relay, now=dt.datetime(2026, 12, 31),
                    task_id_factory=lambda: self.TASK_ID,
                )
            with self.assertRaisesRegex(RelayProtocolError, "continuation_task_id_invalid"):
                submit_existing_thread_continuation(
                    state, "Test.", self.relay, now=self.now,
                    task_id_factory=lambda: "not-a-uuid",
                )
            self.assertEqual(self.git.writes, [])

    def test_rejects_non_staging_relay_before_state_access(self):
        class FakeRelay:
            request_branch = "requests"
            result_branch = "results"
        with self.assertRaisesRegex(RelayProtocolError, "staging_relay_required"):
            submit_existing_thread_continuation(
                Path("missing.json"), "Test.", FakeRelay(), now=self.now
            )

    def test_conflicting_task_id_never_overwrites_existing_request(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "thread-identity.json"
            self.save_state(state)
            first = self.submit(state)
            path = f"tasks/{self.TASK_ID.hex}.json"
            original = self.git.read("requests-v2", path)

            with self.assertRaisesRegex(RelayProtocolError, "task_id_conflict"):
                self.submit(state, "Drugi sadržaj za isti ID.")

            self.assertEqual(self.git.read("requests-v2", path), original)
            self.assertEqual(self.git.writes, [("requests-v2", path)])
            self.assertEqual(first["status"], "queued")


if __name__ == "__main__":
    unittest.main()
