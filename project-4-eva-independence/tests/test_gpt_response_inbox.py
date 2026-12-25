import datetime as dt
import hashlib
import json
import tempfile
import unittest
import uuid
from pathlib import Path

from gpt_response_inbox import acknowledge_responses, load_pending_responses


class GPTResponseInboxTests(unittest.TestCase):
    def make_receipt(self, event_id):
        response = "Continue with the verified test result."
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        return {
            "schema_version": 1,
            "event_id": event_id,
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
            self.assertEqual(acknowledge_responses(inbox, paths), 1)
            self.assertFalse((inbox / f"{event_id}.json").exists())
            self.assertTrue((inbox / "processed" / f"{event_id}.json").exists())
            self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_rejects_modified_response_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "d" * 32
            receipt = self.make_receipt(event_id)
            receipt["response_sha256"] = "0" * 64
            (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(load_pending_responses(inbox), ([], []))


    def test_rejects_noncanonical_correlation_id(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "e" * 32
            receipt = self.make_receipt(event_id)
            receipt["correlation_id"] = "not-a-uuid"
            (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_rejects_naive_receipt_timestamp(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "f" * 32
            receipt = self.make_receipt(event_id)
            receipt["recorded_at"] = "2026-12-25T17:35:40"
            (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_rejects_unknown_receipt_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "a" * 32
            receipt = self.make_receipt(event_id)
            receipt["unreviewed_metadata"] = "must not pass"
            (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(load_pending_responses(inbox), ([], []))

if __name__ == "__main__":
    unittest.main()
