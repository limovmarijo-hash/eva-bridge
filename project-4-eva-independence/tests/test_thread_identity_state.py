from __future__ import annotations

import datetime as dt
import hashlib
import json
import tempfile
import unittest
import uuid
from pathlib import Path

from thread_identity_state import (
    ThreadIdentityStateError,
    load_confirmed_thread_state,
    save_confirmed_thread_state,
)


class ThreadIdentityStateTests(unittest.TestCase):
    def make_receipt(self, *, status="response_received", response="Potvrđen odgovor.", at=None):
        timestamp = at or dt.datetime.now(dt.timezone.utc)
        return {
            "schema_version": 1,
            "event_id": "a" * 32,
            "thread_id": "0123456789abcdef0123456789abcdef",
            "correlation_id": str(uuid.uuid4()),
            "status": status,
            "recorded_at": timestamp.isoformat(),
            "response_received_at": timestamp.isoformat(),
            "response_sha256": hashlib.sha256(response.encode("utf-8")).hexdigest(),
            "response_text": response,
        }

    def test_round_trip_requires_confirmed_response_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "state" / "thread.json"
            receipt = self.make_receipt()
            saved = save_confirmed_thread_state(
                path, thread_id="0123456789abcdef0123456789abcdef", receipt=receipt
            )
            loaded = load_confirmed_thread_state(path)
            self.assertEqual(loaded, saved)
            self.assertEqual(loaded["receipt_event_id"], "a" * 32)
            self.assertNotIn("response_text", loaded)

    def test_rejects_pending_or_failed_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            for status in ("submitted_attempted", "failed", "pending"):
                with self.subTest(status=status):
                    with self.assertRaisesRegex(ThreadIdentityStateError, "response_not_confirmed"):
                        save_confirmed_thread_state(
                            path, thread_id="0123456789abcdef0123456789abcdef",
                            receipt=self.make_receipt(status=status),
                        )
            self.assertFalse(path.exists())

    def test_rejects_receipt_for_different_thread(self):
        with tempfile.TemporaryDirectory() as temp:
            receipt = self.make_receipt()
            receipt["thread_id"] = "fedcba9876543210fedcba9876543210"
            with self.assertRaisesRegex(ThreadIdentityStateError, "receipt_thread_id_mismatch"):
                save_confirmed_thread_state(
                    Path(temp) / "thread.json",
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=receipt,
                )

    def test_rejects_receipt_with_wrong_response_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            receipt = self.make_receipt()
            receipt["response_sha256"] = "0" * 64
            with self.assertRaisesRegex(ThreadIdentityStateError, "response_hash_mismatch"):
                save_confirmed_thread_state(
                    Path(temp) / "thread.json",
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=receipt,
                )

    def test_rejects_invalid_thread_id(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ThreadIdentityStateError, "invalid_thread_id"):
                save_confirmed_thread_state(
                    Path(temp) / "thread.json",
                    thread_id="short",
                    receipt=self.make_receipt(),
                )

    def test_rejects_stale_receipt_on_save(self):
        with tempfile.TemporaryDirectory() as temp:
            old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=8)
            with self.assertRaisesRegex(ThreadIdentityStateError, "confirmation_receipt_stale"):
                save_confirmed_thread_state(
                    Path(temp) / "thread.json",
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(at=old),
                )

    def test_rejects_stale_state_on_load(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime.now(dt.timezone.utc)
            save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(at=now),
                now=now,
            )
            with self.assertRaisesRegex(ThreadIdentityStateError, "thread_state_stale"):
                load_confirmed_thread_state(path, now=now + dt.timedelta(days=8))

    def test_rejects_extra_or_missing_state_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(),
            )
            state = json.loads(path.read_text(encoding="utf-8"))
            state["active_url"] = "https://chatgpt.com/c/" + state["thread_id"]
            path.write_text(json.dumps(state), encoding="utf-8")
            with self.assertRaisesRegex(ThreadIdentityStateError, "thread_state_schema_mismatch"):
                load_confirmed_thread_state(path)

    def test_rejects_missing_state(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ThreadIdentityStateError, "thread_state_missing"):
                load_confirmed_thread_state(Path(temp) / "missing.json")


if __name__ == "__main__":
    unittest.main()
