from __future__ import annotations
import json, tempfile, time, unittest
from pathlib import Path
from chatgpt_handoff import HandoffQueue
from chatgpt_ui_worker import ensure_mission_request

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
    def test_mission_automatically_queues_next_only_on_continue(self):
        mission = "Improve Project 4"
        ensure_mission_request(self.queue, mission, 3)
        first = self.queue.claim_next()
        self.assertEqual(first["cycle"], 0)
        self.assertEqual(first["mission"], mission)
        self.queue.complete(first["request_id"], "Task complete.\nEVA_CONTINUE")
        ensure_mission_request(self.queue, mission, 3)
        second = self.queue.claim_next()
        self.assertEqual(second["cycle"], 1)
        self.queue.complete(second["request_id"], "Mission complete.\nEVA_STOP")
        ensure_mission_request(self.queue, mission, 3)
        self.assertIsNone(self.queue.claim_next())

if __name__ == "__main__":
    unittest.main()
