import datetime as dt
import hashlib
import json
import tempfile
import unittest
import uuid
from pathlib import Path

from gpt_response_inbox import (
    acknowledge_responses,
    load_pending_responses,
    persist_confirmed_thread_identity,
)
from thread_identity_state import (
    ThreadIdentityStateError,
    load_confirmed_thread_state,
)


class GPTResponseInboxTests(unittest.TestCase):
    def make_receipt(self, event_id):
        response = "Continue with the verified test result."
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        return {
            "schema_version": 1,
            "event_id": event_id,
            "thread_id": "0123456789abcdef0123456789abcdef",
            "correlation_id": str(uuid.uuid4()),
            "status": "response_received",
            "recorded_at": now,
            "response_received_at": now,
            "response_sha256": hashlib.sha256(response.encode("utf-8")).hexdigest(),
            "response_text": response,
        }

    def test_loads_verified_response_and_acknowledges_without_deleting(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "c" * 32
            (inbox / f"{event_id}.json").write_text(
                json.dumps(self.make_receipt(event_id)), encoding="utf-8"
            )
            responses, paths = load_pending_responses(inbox)
            self.assertEqual(len(responses), 1)
            self.assertEqual(responses[0]["event_id"], event_id)
            self.assertEqual(responses[0]["thread_id"], "0123456789abcdef0123456789abcdef")
            self.assertEqual(acknowledge_responses(inbox, paths), 1)
            self.assertFalse((inbox / f"{event_id}.json").exists())
            self.assertTrue((inbox / "processed" / f"{event_id}.json").exists())
            self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_rejects_missing_or_malformed_thread_id(self):
        for thread_id in (None, "invalid thread id"):
            with self.subTest(thread_id=thread_id), tempfile.TemporaryDirectory() as temp:
                inbox = Path(temp)
                event_id = "e" * 32
                receipt = self.make_receipt(event_id)
                if thread_id is None:
                    receipt.pop("thread_id")
                else:
                    receipt["thread_id"] = thread_id
                (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")
                self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_rejects_modified_response_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "d" * 32
            receipt = self.make_receipt(event_id)
            receipt["response_sha256"] = "0" * 64
            (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_persists_confirmed_thread_state_before_acknowledging(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"
            event_id = "a" * 32
            receipt = self.make_receipt(event_id)
            (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")

            moved = persist_confirmed_thread_identity(inbox, state_path)

            self.assertEqual(moved, 1)
            state = load_confirmed_thread_state(state_path)
            self.assertEqual(state["thread_id"], receipt["thread_id"])
            self.assertEqual(state["receipt_event_id"], event_id)
            self.assertNotIn("response_text", state)
            self.assertTrue((inbox / "processed" / f"{event_id}.json").is_file())
            self.assertEqual(persist_confirmed_thread_identity(inbox, state_path), 0)

    def test_does_not_acknowledge_receipt_when_state_provenance_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"
            event_id = "b" * 32
            receipt = self.make_receipt(event_id)
            receipt["correlation_id"] = "not-a-uuid"
            source = inbox / f"{event_id}.json"
            source.write_text(json.dumps(receipt), encoding="utf-8")

            with self.assertRaisesRegex(ThreadIdentityStateError, "invalid_receipt_correlation_id"):
                persist_confirmed_thread_identity(inbox, state_path)

            self.assertTrue(source.is_file())
            self.assertFalse(state_path.exists())
            self.assertFalse((inbox / "processed").exists())


if __name__ == "__main__":
    unittest.main()
