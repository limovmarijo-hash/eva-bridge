from __future__ import annotations

import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from thread_identity_state import (
    ThreadIdentityError,
    build_thread_identity,
    load_thread_identity,
    record_thread_identity,
)

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 28, 5, 0, tzinfo=UTC)
LATER = dt.datetime(2026, 12, 28, 5, 2, tzinfo=UTC)
CID = "a1b2c3d4-e5f6-4789-8abc-0123456789ab"
CID2 = "b1b2c3d4-e5f6-4789-8abc-0123456789ab"
THREAD = "AbCdEfGhIjKlMnOpQrStUvWxYz_123456"
THREAD2 = "ZyXwVuTsRqPoNmLkJiHgFeDcBa_654321"


def response(**overrides):
    value = {
        "schema_version": 1,
        "correlation_id": CID,
        "submitted_at": "2026-12-28T04:59:00+00:00",
        "captured_at": "2026-12-28T04:59:30+00:00",
        "response_text": "Verified correlated response body.",
    }
    value.update(overrides)
    return value


def build_identity(envelope, url, *, now=NOW, expected_correlation_id=None):
    expected = expected_correlation_id or envelope.get("correlation_id")
    return build_thread_identity(
        envelope, url, expected_correlation_id=expected, now=now
    )


def record_identity(path, envelope, url, *, now=NOW, expected_correlation_id=None):
    expected = expected_correlation_id or envelope.get("correlation_id")
    return record_thread_identity(
        path, envelope, url, expected_correlation_id=expected, now=now
    )


class ThreadIdentityStateTests(unittest.TestCase):
    def test_builds_minimal_record_from_confirmed_response_and_chatgpt_url(self):
        record = build_identity(response(), f"https://chatgpt.com/c/{THREAD}", now=NOW)
        self.assertEqual(record["thread_id"], THREAD)
        self.assertEqual(record["status"], "response_received")
        self.assertEqual(record["host"], "chatgpt.com")
        self.assertEqual(record["provenance"], "correlated_ui_response_plus_active_chrome_omnibox")
        self.assertNotIn("response_text", record)
        self.assertNotIn("observed_url", record)
        self.assertEqual(len(record["response_sha256"]), 64)

    def test_accepts_legacy_chat_openai_host(self):
        record = build_identity(response(), f"https://chat.openai.com/c/{THREAD}", now=NOW)
        self.assertEqual(record["host"], "chat.openai.com")

    def test_round_trip_is_atomic_and_read_back_validates(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state" / "thread.json"
            written = record_identity(path, response(), f"https://chatgpt.com/c/{THREAD}", now=NOW)
            loaded = load_thread_identity(path)
            self.assertEqual(loaded, written)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["thread_id"], THREAD)

    def test_invalid_new_evidence_does_not_overwrite_existing_state(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "thread.json"
            original = record_identity(path, response(), f"https://chatgpt.com/c/{THREAD}", now=NOW)
            with self.assertRaises(ThreadIdentityError):
                record_identity(path, response(response_text=""), f"https://chatgpt.com/c/{THREAD}", now=NOW)
            self.assertEqual(load_thread_identity(path), original)

    def test_stale_response_cannot_overwrite_newer_thread(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "thread.json"
            newer = response(
                correlation_id=CID2,
                submitted_at="2026-12-28T05:00:00+00:00",
                captured_at="2026-12-28T05:00:30+00:00",
                response_text="Newer confirmed response.",
            )
            current = record_identity(path, newer, f"https://chatgpt.com/c/{THREAD2}", now=LATER)
            with self.assertRaisesRegex(ThreadIdentityError, "stale_thread_identity_update"):
                record_identity(path, response(), f"https://chatgpt.com/c/{THREAD}", now=LATER)
            self.assertEqual(load_thread_identity(path), current)

    def test_same_confirmed_event_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "thread.json"
            first = record_identity(path, response(), f"https://chatgpt.com/c/{THREAD}", now=NOW)
            second = record_identity(path, response(), f"https://chatgpt.com/c/{THREAD}", now=LATER)
            self.assertEqual(second, first)
            self.assertEqual(load_thread_identity(path), first)

    def test_equal_capture_time_with_different_event_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "thread.json"
            first = record_identity(path, response(), f"https://chatgpt.com/c/{THREAD}", now=NOW)
            competing = response(correlation_id=CID2, response_text="Different response.")
            with self.assertRaisesRegex(ThreadIdentityError, "thread_identity_timestamp_conflict"):
                record_identity(path, competing, f"https://chatgpt.com/c/{THREAD2}", now=NOW)
            self.assertEqual(load_thread_identity(path), first)

    def test_rejects_response_from_a_different_activation_event(self):
        url = f"https://chatgpt.com/c/{THREAD}"
        with self.assertRaisesRegex(ThreadIdentityError, "response_correlation_id_mismatch"):
            build_thread_identity(
                response(), url, expected_correlation_id=CID2, now=NOW
            )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "thread.json"
            with self.assertRaisesRegex(ThreadIdentityError, "response_correlation_id_mismatch"):
                record_thread_identity(
                    path, response(), url, expected_correlation_id=CID2, now=NOW
                )
            self.assertFalse(path.exists())

    def test_rejects_non_chatgpt_or_non_https_urls(self):
        for url in (
            f"http://chatgpt.com/c/{THREAD}",
            f"https://example.com/c/{THREAD}",
            f"https://user@chatgpt.com/c/{THREAD}",
            f"https://chatgpt.com:444/c/{THREAD}",
        ):
            with self.subTest(url=url), self.assertRaises(ThreadIdentityError):
                build_identity(response(), url, now=NOW)

    def test_rejects_ambiguous_or_non_thread_paths(self):
        for url in (
            "https://chatgpt.com/",
            f"https://chatgpt.com/c/{THREAD}/extra",
            f"https://chatgpt.com/share/{THREAD}",
            f"https://chatgpt.com/c/{THREAD}?q=1",
            f"https://chatgpt.com/c/{THREAD}#fragment",
            f"https://chatgpt.com/c/{THREAD}?",
            f"https://chatgpt.com/c/{THREAD}#",
        ):
            with self.subTest(url=url), self.assertRaises(ThreadIdentityError):
                build_identity(response(), url, now=NOW)

    def test_rejects_malformed_thread_ids(self):
        for thread_id in ("short", "bad/id/path", "contains space", "x" * 81):
            with self.subTest(thread_id=thread_id), self.assertRaises(ThreadIdentityError):
                build_identity(response(), f"https://chatgpt.com/c/{thread_id}", now=NOW)

    def test_rejects_unconfirmed_or_malformed_response_envelopes(self):
        invalid = (
            response(response_text="  "),
            response(response_text="x" * 30001),
            response(schema_version=True),
            response(correlation_id="not-a-uuid"),
            response(extra="unexpected"),
            {"schema_version": 1},
        )
        for envelope in invalid:
            with self.subTest(envelope=envelope), self.assertRaises(ThreadIdentityError):
                build_identity(envelope, f"https://chatgpt.com/c/{THREAD}", now=NOW)

    def test_rejects_naive_or_out_of_order_timestamps(self):
        for envelope in (
            response(submitted_at="2026-12-28T04:59:00"),
            response(captured_at="2026-12-28T04:58:00+00:00"),
        ):
            with self.subTest(envelope=envelope), self.assertRaises(ThreadIdentityError):
                build_identity(envelope, f"https://chatgpt.com/c/{THREAD}", now=NOW)

    def test_rejects_invalid_record_on_read(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "thread.json"
            path.write_text(json.dumps({"schema_version": 1, "thread_id": THREAD}), encoding="utf-8")
            with self.assertRaises(ThreadIdentityError):
                load_thread_identity(path)

    def test_rejects_tampered_hash_and_unknown_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "thread.json"
            record_identity(path, response(), f"https://chatgpt.com/c/{THREAD}", now=NOW)
            value = json.loads(path.read_text(encoding="utf-8"))
            value["response_sha256"] = "0" * 64
            value["provenance"] = "copied_from_active_url"
            path.write_text(json.dumps(value), encoding="utf-8")
            with self.assertRaises(ThreadIdentityError):
                load_thread_identity(path)

    def test_rejects_symlink_state_path_when_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target.json"
            target.write_text("{}", encoding="utf-8")
            link = root / "link.json"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation is not permitted in this environment")
            with self.assertRaises(ThreadIdentityError):
                load_thread_identity(link)
            with self.assertRaises(ThreadIdentityError):
                record_identity(link, response(), f"https://chatgpt.com/c/{THREAD}", now=NOW)

    def test_rejects_symlink_parent_directory_when_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target_dir = root / "target"
            target_dir.mkdir()
            linked_dir = root / "linked"
            try:
                linked_dir.symlink_to(target_dir, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlink creation is not permitted in this environment")
            with self.assertRaises(ThreadIdentityError):
                record_identity(linked_dir / "thread.json", response(), f"https://chatgpt.com/c/{THREAD}", now=NOW)


if __name__ == "__main__":
    unittest.main()
