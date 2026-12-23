import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eva_core import MemoryStore

class MemoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = MemoryStore(Path(self.tmp.name) / "eva.sqlite3")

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

if __name__ == "__main__":
    unittest.main()
