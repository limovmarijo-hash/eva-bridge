from __future__ import annotations
import json, tempfile, time, unittest
from pathlib import Path
from chatgpt_handoff import HandoffQueue

class HandoffQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.queue = HandoffQueue(self.root)
    def tearDown(self):
        self.temp.cleanup()
    def test_enqueue_and_atomic_claim(self):
        request_id = self.queue.enqueue("Test next task", "Please inspect the test suite.")
        record = self.queue.claim_next()
        self.assertEqual(record["request_id"], request_id)
        self.assertIn("EVA-HANDOFF-" + request_id, record["prompt"])
        self.assertIsNone(self.queue.claim_next())
    def test_complete_persists_response(self):
        request_id = self.queue.enqueue("Test", "Do the task.")
        self.queue.claim_next()
        self.queue.complete(request_id, "Completed with evidence.")
        saved = json.loads((self.root / "completed" / (request_id + ".json")).read_text())
        self.assertEqual(saved["result"]["response"], "Completed with evidence.")
        self.assertFalse((self.root / "inflight" / (request_id + ".json")).exists())
    def test_failure_is_recorded(self):
        request_id = self.queue.enqueue("Test", "Do the task.")
        self.queue.claim_next()
        self.queue.fail(request_id, "chatgpt_unavailable")
        saved = json.loads((self.root / "failed" / (request_id + ".json")).read_text())
        self.assertEqual(saved["result"]["error"], "chatgpt_unavailable")
    def test_recover_stale_claim(self):
        request_id = self.queue.enqueue("Test", "Do the task.")
        record = self.queue.claim_next()
        path = self.root / "inflight" / (request_id + ".json")
        record["claimed_at"] = time.time() - 600
        path.write_text(json.dumps(record), encoding="utf-8")
        self.assertEqual(self.queue.recover_inflight(minimum_age_seconds=300), 1)
        self.assertTrue((self.root / "pending" / path.name).exists())
    def test_reject_invalid_request(self):
        with self.assertRaises(ValueError):
            self.queue.enqueue("Test", "Prompt", task_id="../bad")
        with self.assertRaises(ValueError):
            self.queue.enqueue("", "Prompt")

if __name__ == "__main__":
    unittest.main()
