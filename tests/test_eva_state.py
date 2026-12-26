import json
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "eva_state.py"


class EvaStateLeaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "state.sqlite3"

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args, ok=True):
        p = subprocess.run(
            [sys.executable, str(SCRIPT), "--db", str(self.db), *args],
            text=True, capture_output=True
        )
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
        else:
            self.assertNotEqual(p.returncode, 0, p.stderr + p.stdout)
        return p

    def add(self, title="task", *extra):
        return json.loads(self.run_cli("add", title, *extra).stdout)["task_id"]

    def wake(self, lease="30"):
        return json.loads(self.run_cli("wake", "--lease", lease).stdout)

    def test_expired_worker_cannot_complete_after_reclaim(self):
        task = self.add()
        first = self.wake("0.0001")
        time.sleep(0.03)
        second = self.wake("30")
        self.assertEqual(first["task_id"], task)
        self.assertEqual(second["task_id"], task)
        self.assertNotEqual(first["claim_token"], second["claim_token"])
        self.run_cli("complete", task, "--claim-token", first["claim_token"], ok=False)
        self.run_cli("complete", task, "--claim-token", second["claim_token"], "--result", "verified")
        self.assertIn('"ok": true', self.run_cli("verify").stdout)

    def test_expired_worker_cannot_block_after_reclaim(self):
        task = self.add()
        first = self.wake("0.0001")
        time.sleep(0.03)
        second = self.wake("30")
        self.run_cli("block", task, "--claim-token", first["claim_token"], "--reason", "stale", ok=False)
        self.run_cli("block", task, "--claim-token", second["claim_token"], "--reason", "real obstacle")
        rows = json.loads(self.run_cli("list").stdout)
        self.assertEqual(rows[0]["status"], "blocked")

    def test_reclaim_closes_old_cycle_as_expired(self):
        self.add()
        first = self.wake("0.0001")
        time.sleep(0.03)
        second = self.wake("30")
        events = json.loads(self.run_cli("history", "--limit", "20").stdout)
        expired = [e for e in events if e["kind"] == "lease_expired"]
        self.assertEqual(len(expired), 1)
        self.assertEqual(expired[0]["task_id"], first["task_id"])
        self.assertNotEqual(first["cycle_id"], second["cycle_id"])

    def test_dependency_blocks_until_parent_completed(self):
        parent = self.add("parent")
        child = self.add("child", "--depends-on", parent)
        first = self.wake()
        self.assertEqual(first["task_id"], parent)
        self.assertIsNone(self.wake()["task"])
        self.run_cli("complete", parent, "--claim-token", first["claim_token"])
        self.assertEqual(self.wake()["task_id"], child)
        self.assertIn('"ok": true', self.run_cli("verify").stdout)

    def test_missing_dependency_fails_verify_and_is_not_woken(self):
        self.add("orphan", "--depends-on", "task_does_not_exist")
        self.assertIsNone(self.wake()["task"])
        self.run_cli("verify", ok=False)

    def test_nonpositive_lease_rejected(self):
        self.add()
        self.run_cli("wake", "--lease", "0", ok=False)

    def test_concurrent_workers_claim_distinct_tasks(self):
        self.add("first")
        self.add("second")
        barrier = threading.Barrier(2)

        def claim():
            barrier.wait()
            return self.wake()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: claim(), range(2)))
        ids = [r["task_id"] for r in results]
        self.assertEqual(len(set(ids)), 2)
        self.assertTrue(all(r.get("claim_token") for r in results))

    def test_legacy_database_is_migrated_additively(self):
        c = sqlite3.connect(self.db)
        c.executescript("""
            CREATE TABLE tasks(
              id TEXT PRIMARY KEY, title TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 50,
              status TEXT NOT NULL DEFAULT 'queued', next_action TEXT, result TEXT, evidence TEXT,
              depends_on TEXT, lease_until REAL, created_at REAL NOT NULL, updated_at REAL NOT NULL
            );
            CREATE TABLE cycles(
              id TEXT PRIMARY KEY, started_at REAL NOT NULL, finished_at REAL, task_id TEXT,
              status TEXT NOT NULL
            );
            CREATE TABLE events(
              id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, kind TEXT NOT NULL,
              task_id TEXT, cycle_id TEXT, data TEXT NOT NULL
            );
        """)
        c.close()
        self.run_cli("init")
        c = sqlite3.connect(self.db)
        task_cols = {r[1] for r in c.execute("PRAGMA table_info(tasks)")}
        cycle_cols = {r[1] for r in c.execute("PRAGMA table_info(cycles)")}
        c.close()
        self.assertIn("claim_token", task_cols)
        self.assertIn("claim_token", cycle_cols)

if __name__ == "__main__":
    unittest.main()
