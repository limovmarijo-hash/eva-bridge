import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eva_core import MemoryStore, ModelClient

class MemoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = MemoryStore(self.root / "eva.sqlite3")

    def tearDown(self):
        self.tmp.cleanup()

    def test_remember_and_recall(self):
        mid = self.store.remember("Project 4 builds an independent EVA runtime", "project")
        self.assertTrue(mid.startswith("mem_"))
        found = self.store.recall("independent EVA")
        self.assertEqual(len(found), 1)
        self.assertIn("independent EVA", found[0]["content"])

    def test_messages_are_session_isolated(self):
        self.store.add_message("s1", "user", "hello")
        self.store.add_message("s1", "assistant", "hi")
        self.store.add_message("s2", "user", "other")
        self.assertEqual(self.store.recent_messages("s1"), [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi"}])

    def test_empty_memory_rejected(self):
        with self.assertRaises(ValueError):
            self.store.remember("   ")

    def test_event_ledger_detects_tampering(self):
        self.store.remember("keep this decision", "project")
        self.assertTrue(self.store.verify_ledger()["ok"])
        with self.store.connect() as c:
            c.execute("UPDATE events SET payload_json='{}' WHERE seq=1")
        self.assertFalse(self.store.verify_ledger()["ok"])

    def test_ledger_detects_memory_table_tampering(self):
        self.store.remember("original memory content", "project")
        with self.store.connect() as c:
            c.execute("UPDATE memories SET content='silently changed' ")
        result = self.store.verify_ledger()
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "memory_event_mismatch")

    def test_ledger_detects_missing_event_for_message(self):
        self.store.add_message("session-a", "user", "important message")
        with self.store.connect() as c:
            c.execute("DELETE FROM events WHERE event_type='message.created'")
        result = self.store.verify_ledger()
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "message_event_mismatch")

    def test_export_import_round_trip(self):
        self.store.remember("portable memory", "project")
        self.store.add_message("session-a", "user", "hello")
        archive = self.root / "eva-export.json"
        result = self.store.export_json(archive)
        self.assertTrue(result["ok"])
        restored = MemoryStore(self.root / "restored.sqlite3")
        imported = restored.import_json(archive)
        self.assertTrue(imported["ledger"]["ok"])
        self.assertEqual(restored.recall("portable")[0]["content"], "portable memory")
        self.assertEqual(restored.recent_messages("session-a")[0]["content"], "hello")

    def test_export_checksum_rejects_modified_file(self):
        self.store.remember("protected")
        archive = self.root / "eva-export.json"
        self.store.export_json(archive)
        data = json.loads(archive.read_text(encoding="utf-8"))
        data["data"]["memories"][0]["content"] = "tampered"
        archive.write_text(json.dumps(data), encoding="utf-8")
        restored = MemoryStore(self.root / "empty.sqlite3")
        with self.assertRaises(ValueError):
            restored.import_json(archive)

    def test_import_refuses_nonempty_database(self):
        self.store.remember("source")
        archive = self.root / "eva-export.json"
        self.store.export_json(archive)
        other = MemoryStore(self.root / "other.sqlite3")
        other.remember("existing")
        with self.assertRaises(RuntimeError):
            other.import_json(archive)

    def test_connection_closes_after_success(self):
        with patch.object(self.store, "connect", wraps=self.store.connect) as connect:
            with connect() as c:
                c.execute("SELECT 1")
            with self.assertRaises(sqlite3.ProgrammingError):
                c.execute("SELECT 1")

    def test_connection_closes_and_rolls_back_after_exception(self):
        with patch.object(self.store, "connect", wraps=self.store.connect) as connect:
            with self.assertRaises(RuntimeError):
                with connect() as c:
                    c.execute(
                        "INSERT INTO memories(id,created_at,category,content,source) VALUES(?,?,?,?,?)",
                        ("mem_rollback_test", 1.0, "test", "must roll back", "test"),
                    )
                    raise RuntimeError("forced rollback")
            with self.assertRaises(sqlite3.ProgrammingError):
                c.execute("SELECT 1")
        with self.store.connect() as c:
            count = c.execute(
                "SELECT COUNT(*) FROM memories WHERE id='mem_rollback_test'"
            ).fetchone()[0]
        self.assertEqual(count, 0)

class ModelClientTests(unittest.TestCase):
    def test_ollama_response_adapter(self):
        payload = {"message": {"content": "Pozdrav iz lokalnog modela"}}
        response = io.BytesIO(json.dumps(payload).encode("utf-8"))
        with patch("eva_core.urllib.request.urlopen", return_value=response):
            client = ModelClient("ollama", "http://localhost:11434", "test-model")
            self.assertEqual(client.chat([{"role": "user", "content": "Bok"}]),
                             "Pozdrav iz lokalnog modela")

    def test_openai_compatible_response_adapter(self):
        payload = {"choices": [{"message": {"content": "Hello from alternate backend"}}]}
        response = io.BytesIO(json.dumps(payload).encode("utf-8"))
        with patch("eva_core.urllib.request.urlopen", return_value=response):
            client = ModelClient("openai-compatible", "https://example.invalid/v1", "test-model")
            self.assertEqual(client.chat([{"role": "user", "content": "Hi"}]),
                             "Hello from alternate backend")

if __name__ == "__main__":
    unittest.main()
