import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chat_service import (
    build_chat_messages,
    model_is_available,
    validate_local_ollama_url,
)
from eva_core import MemoryStore
from voice_input import normalize_transcription


class ChatServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = MemoryStore(Path(self.temp.name) / "project4.sqlite3")

    def tearDown(self):
        self.temp.cleanup()

    def test_chat_context_uses_only_current_session_and_relevant_memory(self):
        self.store.remember("Korisnik preferira hrvatski jezik", "preference")
        self.store.add_message("session-a", "user", "Korisnik preferira hrvatski jezik")
        self.store.add_message("session-a", "assistant", "Naravno.")
        self.store.add_message("session-b", "user", "Ovo ne smije ući u sesiju A")

        messages = build_chat_messages(self.store, "session-a")
        self.assertEqual([m["role"] for m in messages], ["system", "user", "assistant"])
        self.assertIn("Korisnik preferira hrvatski jezik", messages[0]["content"])
        self.assertNotIn("Ovo ne smije ući", str(messages))

    def test_chat_context_has_system_message_even_without_history(self):
        messages = build_chat_messages(self.store, "new-session")
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["role"], "system")

    def test_only_local_ollama_urls_are_accepted(self):
        self.assertEqual(
            validate_local_ollama_url("http://127.0.0.1:11434/"),
            "http://127.0.0.1:11434",
        )
        for url in (
            "https://127.0.0.1:11434",
            "http://example.com:11434",
            "http://127.0.0.1:1234",
            "http://user:pass@127.0.0.1:11434",
            "http://127.0.0.1:11434/api",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_local_ollama_url(url)

    def test_model_catalogue_check_does_not_load_model(self):
        payload = {"models": [{"name": "qwen2.5:0.5b"}]}
        response = io.BytesIO(json.dumps(payload).encode("utf-8"))
        with patch("chat_service.urllib.request.urlopen", return_value=response) as opener:
            self.assertTrue(model_is_available("http://127.0.0.1:11434", "qwen2.5:0.5b"))
            opener.assert_called_once()

    def test_model_catalogue_failure_is_reported_as_unavailable(self):
        with patch("chat_service.urllib.request.urlopen", side_effect=OSError("offline")):
            self.assertFalse(model_is_available("http://127.0.0.1:11434", "qwen2.5:0.5b"))

    def test_whisper_segments_are_joined_without_empty_segments(self):
        class Segment:
            def __init__(self, text):
                self.text = text

        self.assertEqual(
            normalize_transcription([Segment(" Dobar "), Segment(""), Segment("dan. ")]),
            "Dobar dan.",
        )


if __name__ == "__main__":
    unittest.main()
