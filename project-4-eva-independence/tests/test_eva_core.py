import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eva_core import MemoryStore, ModelClient, canonical_json, sha256_text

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

    def test_export_uses_one_consistent_database_snapshot(self):
        self.store.remember("snapshot before concurrent write")
        archive = self.root / "snapshot.json"
        original_verify = self.store._verify_ledger_connection
        injected = False

        def verify_after_concurrent_write(connection):
            nonlocal injected
            if not injected:
                injected = True
                self.store.remember("concurrent write after export snapshot")
            return original_verify(connection)

        with patch.object(
            self.store, "_verify_ledger_connection",
            side_effect=verify_after_concurrent_write
        ):
            result = self.store.export_json(archive)

        data = json.loads(archive.read_text(encoding="utf-8"))["data"]
        self.assertEqual(result["memories"], 1)
        self.assertEqual(result["events"], 1)
        self.assertEqual(len(data["memories"]), 1)
        self.assertEqual(len(data["events"]), 1)
        self.assertEqual(self.store.verify_ledger()["checked"], 2)

    def test_import_rolls_back_all_rows_after_mid_import_failure(self):
        source_store = MemoryStore(self.root / "source.sqlite3")
        source_store.remember("memory to import")
        source_store.add_message("session-a", "user", "message to import")
        archive = self.root / "valid-export.json"
        source_store.export_json(archive)

        with self.store.connect() as c:
            c.execute("""
                CREATE TRIGGER reject_message_insert
                BEFORE INSERT ON messages
                BEGIN
                    SELECT RAISE(ABORT, 'forced import failure');
                END
            """)

        with self.assertRaises(sqlite3.IntegrityError):
            self.store.import_json(archive)

        with self.store.connect() as c:
            counts = [
                c.execute("SELECT COUNT(*) FROM memories").fetchone()[0],
                c.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
                c.execute("SELECT COUNT(*) FROM events").fetchone()[0],
            ]
        self.assertEqual(counts, [0, 0, 0])

    def test_import_rejects_unknown_event_type_before_writing(self):
        source_store = MemoryStore(self.root / "source-unknown.sqlite3")
        source_store.remember("memory with unknown event")
        archive = self.root / "unknown-event.json"
        source_store.export_json(archive)
        envelope = json.loads(archive.read_text(encoding="utf-8"))
        body = envelope["data"]
        event = body["events"][0]
        event["event_type"] = "memory.deleted"
        event_core = {
            "id": event["id"],
            "created_at": event["created_at"],
            "event_type": event["event_type"],
            "payload_json": event["payload_json"],
            "prev_hash": event["prev_hash"],
        }
        event["event_hash"] = sha256_text(canonical_json(event_core))
        envelope["sha256"] = sha256_text(canonical_json(body))
        archive.write_text(json.dumps(envelope), encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "unknown_event_type"):
            self.store.import_json(archive)
        with self.store.connect() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM memories").fetchone()[0], 0)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM events").fetchone()[0], 0)

    def test_verify_rejects_unknown_event_type(self):
        self.store.remember("unknown event must be rejected")
        with self.store.connect() as c:
            row = dict(c.execute("SELECT * FROM events WHERE seq=1").fetchone())
            event_core = {
                "id": row["id"],
                "created_at": row["created_at"],
                "event_type": "memory.deleted",
                "payload_json": row["payload_json"],
                "prev_hash": row["prev_hash"],
            }
            c.execute(
                "UPDATE events SET event_type=?, event_hash=? WHERE seq=1",
                ("memory.deleted", sha256_text(canonical_json(event_core))),
            )
        result = self.store.verify_ledger()
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "unknown_event_type")

    def test_verify_rejects_malformed_event_payload(self):
        self.store.remember("malformed event payload must be rejected")
        with self.store.connect() as c:
            row = dict(c.execute("SELECT * FROM events WHERE seq=1").fetchone())
            event_core = {
                "id": row["id"],
                "created_at": row["created_at"],
                "event_type": row["event_type"],
                "payload_json": "[]",
                "prev_hash": row["prev_hash"],
            }
            c.execute(
                "UPDATE events SET payload_json=?, event_hash=? WHERE seq=1",
                ("[]", sha256_text(canonical_json(event_core))),
            )
        result = self.store.verify_ledger()
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "invalid_event_payload")

    def test_import_rejects_malformed_record_structure_before_writing(self):
        source_store = MemoryStore(self.root / "source-malformed.sqlite3")
        source_store.remember("valid source record")
        archive = self.root / "malformed-record.json"
        source_store.export_json(archive)
        envelope = json.loads(archive.read_text(encoding="utf-8"))
        del envelope["data"]["memories"][0]["source"]
        envelope["sha256"] = sha256_text(canonical_json(envelope["data"]))
        archive.write_text(json.dumps(envelope), encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "Invalid record structure"):
            self.store.import_json(archive)
        with self.store.connect() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM memories").fetchone()[0], 0)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM events").fetchone()[0], 0)

class ModelClientTests(unittest.TestCase):
    def test_ollama_response_adapter(self):
        payload = {"message": {"content": "Pozdrav iz lokalnog modela"}}
        response = io.BytesIO(json.dumps(payload).encode("utf-8"))
        with patch("eva_core.urllib.request.urlopen", return_value=response):
            client = ModelClient("ollama", "http://localhost:11434", "test-model")
            self.assertEqual(client.chat([{"role": "user", "content": "Bok"}]),
                             "Pozdrav iz lokalnog modela")

    def test_ollama_json_mode_requests_constrained_json(self):
        captured = {}
        payload = {"message": {"content": "{\\"objective\\": null}"}}
        def fake_urlopen(request, timeout):
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            return io.BytesIO(json.dumps(payload).encode("utf-8"))
        with patch("eva_core.urllib.request.urlopen", side_effect=fake_urlopen):
            client = ModelClient("ollama", "http://localhost:11434", "test-model")
            result = client.chat_json([{"role": "user", "content": "Return JSON"}])
        self.assertEqual(result, "{\\"objective\\": null}")
        self.assertEqual(captured["payload"]["format"], "json")

    def test_openai_compatible_response_adapter(self):
        payload = {"choices": [{"message": {"content": "Hello from alternate backend"}}]}
        response = io.BytesIO(json.dumps(payload).encode("utf-8"))
        with patch("eva_core.urllib.request.urlopen", return_value=response):
            client = ModelClient("openai-compatible", "https://example.invalid/v1", "test-model")
            self.assertEqual(client.chat([{"role": "user", "content": "Hi"}]),
                             "Hello from alternate backend")

if __name__ == "__main__":
    unittest.main()
