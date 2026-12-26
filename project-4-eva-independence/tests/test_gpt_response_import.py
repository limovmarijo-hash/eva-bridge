import datetime as dt
import hashlib
import json
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from eva_local_bridge import Relay
from gpt_response_inbox import load_pending_responses


class GPTResponseImportTests(unittest.TestCase):
    def make_receipt(self, event_id, response_text):
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        return {
            "schema_version": 1,
            "event_id": event_id,
            "correlation_id": str(uuid.uuid4()),
            "status": "response_received",
            "recorded_at": now,
            "response_received_at": now,
            "response_sha256": hashlib.sha256(response_text.encode("utf-8")).hexdigest(),
            "response_text": response_text,
        }

    def run_import(self, response_text):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        relay_path = root / "relay"
        relay_path.mkdir()
        (relay_path / ".git").mkdir()
        inbox = root / "inbox"
        event_id = "a" * 32
        receipt = self.make_receipt(event_id, response_text)
        listing = f"events/{event_id}.json\nactivations/{event_id}.json\n"
        relay = Relay(relay_path, "origin")
        with patch("eva_local_bridge.git", side_effect=[listing, json.dumps(receipt)]):
            imported = relay.import_gpt_responses(inbox)
        return imported, inbox, event_id

    def test_imports_full_response_for_eva_inbox(self):
        response = "Verified continuation report. " + ("x" * 220)
        imported, inbox, event_id = self.run_import(response)
        self.assertEqual(imported, 1)
        pending, paths = load_pending_responses(inbox)
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["event_id"], event_id)
        self.assertEqual(pending[0]["response_text"], response)
        self.assertEqual(len(paths), 1)

    def test_rejects_truncated_fragment_before_inbox_import(self):
        fragment = ". Na samom kraju, kao zaseban zadnji redak, ispiši"
        imported, inbox, event_id = self.run_import(fragment)
        self.assertEqual(imported, 0)
        self.assertFalse((inbox / f"{event_id}.json").exists())


if __name__ == "__main__":
    unittest.main()
