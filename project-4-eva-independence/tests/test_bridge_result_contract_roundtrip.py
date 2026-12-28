from __future__ import annotations

import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eva_local_bridge import MAX_RESULT_BYTES, Relay as LocalBridgeRelay
from staging_bridge_task_relay import StagingBridgeTaskRelay


class BridgeResultContractRoundTripTests(unittest.TestCase):
    def test_oversized_bridge_result_becomes_relay_readable_terminal_error(self):
        task_id = "a" * 32
        now = dt.datetime.now(dt.timezone.utc)
        task = {
            "schema_version": 2,
            "task_id": task_id,
            "created_at": now.isoformat(),
            "expires_at": (now + dt.timedelta(minutes=5)).isoformat(),
            "operation": "health_check",
            "parameters": {},
        }
        files = {}

        def read_file(branch, path):
            if branch == "results-v2" and path == f"results/{task_id}.json":
                local_path = root / "results" / f"{task_id}.json"
                return local_path.read_text(encoding="utf-8") if local_path.exists() else None
            return files.get((branch, path))

        def create_file(branch, path, payload):
            key = (branch, path)
            if key in files:
                raise FileExistsError(path)
            files[key] = payload

        consumer = StagingBridgeTaskRelay(
            request_branch="requests-v2",
            result_branch="results-v2",
            read_file=read_file,
            create_file=create_file,
            now=lambda: now + dt.timedelta(seconds=2),
        )
        self.assertEqual(consumer.submit(task)["status"], "queued")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            producer = LocalBridgeRelay(root, "origin", "requests-v2", "results-v2")
            oversized_success = {
                "schema_version": 1,
                "task_id": task_id,
                "operation": "health_check",
                "status": "success",
                "completed_at": (now + dt.timedelta(seconds=1)).isoformat(),
                "result": {"text": "€" * 1_000_001},
            }
            with patch("eva_local_bridge.git"):
                producer.publish_result(task_id, oversized_success)

            raw = (root / "results" / f"{task_id}.json").read_bytes()
            self.assertLessEqual(len(raw), MAX_RESULT_BYTES)
            status = consumer.get_status(task_id)

        self.assertEqual(status["status"], "error")
        self.assertEqual(status["task_id"], task_id)
        self.assertEqual(status["error_code"], "result_too_large")


if __name__ == "__main__":
    unittest.main()
