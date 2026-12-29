from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import uuid
from pathlib import Path

from thread_identity_state import (
    ThreadIdentityStateError,
    load_confirmed_thread_state,
    save_confirmed_thread_state,
)


class ThreadIdentityStateTests(unittest.TestCase):
    def make_receipt(self, *, status="response_received", response="Potvrđen odgovor.", at=None, event_id="a" * 32):
        timestamp = at or dt.datetime.now(dt.timezone.utc)
        return {
            "schema_version": 1,
            "event_id": event_id,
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

    def test_rejects_symlinked_parent_on_save(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            real_parent = root / "real"
            real_parent.mkdir()
            linked_parent = root / "linked"
            try:
                linked_parent.symlink_to(real_parent, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are unavailable on this host")
            with self.assertRaisesRegex(ThreadIdentityStateError, "state_parent_symlink_rejected"):
                save_confirmed_thread_state(
                    linked_parent / "thread.json",
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(),
                )
            self.assertFalse((real_parent / "thread.json").exists())

    def test_rejects_symlinked_parent_on_load(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            real_parent = root / "real"
            real_parent.mkdir()
            actual_state = real_parent / "thread.json"
            save_confirmed_thread_state(
                actual_state,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(),
            )
            linked_parent = root / "linked"
            try:
                linked_parent.symlink_to(real_parent, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are unavailable on this host")
            with self.assertRaisesRegex(ThreadIdentityStateError, "state_parent_symlink_rejected"):
                load_confirmed_thread_state(linked_parent / "thread.json")

    def test_rejects_parent_traversal_after_symlink_on_save(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            actual_parent = root / "actual"
            linked_target = actual_parent / "child"
            unexpected_parent = actual_parent / "victim"
            linked_target.mkdir(parents=True)
            unexpected_parent.mkdir()
            linked_parent = root / "linked"
            try:
                linked_parent.symlink_to(linked_target, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are unavailable on this host")
            path = linked_parent / ".." / "victim" / "thread.json"
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_parent_path_traversal_rejected"
            ):
                save_confirmed_thread_state(
                    path,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(),
                )
            self.assertFalse((unexpected_parent / "thread.json").exists())

    def test_rejects_parent_traversal_after_symlink_on_load(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            actual_parent = root / "actual"
            linked_target = actual_parent / "child"
            unexpected_parent = actual_parent / "victim"
            linked_target.mkdir(parents=True)
            unexpected_parent.mkdir()
            state_path = unexpected_parent / "thread.json"
            save_confirmed_thread_state(
                state_path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(),
            )
            linked_parent = root / "linked"
            try:
                linked_parent.symlink_to(linked_target, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are unavailable on this host")
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_parent_path_traversal_rejected"
            ):
                load_confirmed_thread_state(
                    linked_parent / ".." / "victim" / "thread.json"
                )

    def test_rejects_older_receipt_replacing_newer_state(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime.now(dt.timezone.utc)
            saved = save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(at=now, event_id="b" * 32),
                now=now,
            )
            older = self.make_receipt(at=now - dt.timedelta(minutes=1), event_id="c" * 32)
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "older_confirmation_cannot_replace_newer_state"
            ):
                save_confirmed_thread_state(
                    path,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=older,
                    now=now,
                )
            self.assertEqual(load_confirmed_thread_state(path, now=now), saved)

    def test_allows_exact_receipt_replay_idempotently(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime.now(dt.timezone.utc)
            receipt = self.make_receipt(at=now)
            saved = save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=receipt,
                now=now,
            )
            replayed = save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=receipt,
                now=now,
            )
            self.assertEqual(replayed, saved)

    def test_rejects_same_event_id_with_conflicting_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime.now(dt.timezone.utc)
            first = self.make_receipt(at=now, event_id="d" * 32)
            save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=first,
                now=now,
            )
            conflicting = self.make_receipt(at=now, event_id="d" * 32)
            with self.assertRaisesRegex(ThreadIdentityStateError, "receipt_event_replay_conflict"):
                save_confirmed_thread_state(
                    path,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=conflicting,
                    now=now,
                )

    def test_rejects_equal_timestamp_from_different_event(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime.now(dt.timezone.utc)
            save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(at=now, event_id="e" * 32),
                now=now,
            )
            with self.assertRaisesRegex(ThreadIdentityStateError, "equal_time_confirmation_conflict"):
                save_confirmed_thread_state(
                    path,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(at=now, event_id="f" * 32),
                    now=now,
                )

    def test_allows_newer_receipt_to_replace_older_state(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime.now(dt.timezone.utc)
            first = self.make_receipt(at=now, event_id="1" * 32)
            save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=first,
                now=now,
            )
            later = now + dt.timedelta(seconds=1)
            second = self.make_receipt(at=later, event_id="2" * 32)
            saved = save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=second,
                now=later,
            )
            self.assertEqual(load_confirmed_thread_state(path, now=later), saved)
            self.assertEqual(saved["receipt_event_id"], "2" * 32)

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

    def test_rejects_unknown_offset_receipt_on_save(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime(2026, 12, 29, 10, 0, tzinfo=dt.timezone.utc)
            receipt = self.make_receipt(at=now)
            # RFC 3339 -00:00 is an unknown offset, not confirmed UTC.
            receipt["response_received_at"] = "2026-12-28T10:00:00-00:00"

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "timestamp_must_be_utc"
            ):
                save_confirmed_thread_state(
                    path,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=receipt,
                    now=now,
                )

            self.assertFalse(path.exists())

    def test_rejects_confirmation_receipt_too_far_in_future_on_save(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime(2026, 12, 29, 12, 0, tzinfo=dt.timezone.utc)
            future = now + dt.timedelta(minutes=5, seconds=1)

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "confirmation_timestamp_in_future"
            ):
                save_confirmed_thread_state(
                    path,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(at=future),
                    now=now,
                )

            self.assertFalse(path.exists())

    def test_rejects_persisted_state_too_far_in_future_on_load(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime(2026, 12, 29, 12, 0, tzinfo=dt.timezone.utc)
            save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(at=now),
                now=now,
            )
            state = json.loads(path.read_text(encoding="utf-8"))
            future = now + dt.timedelta(minutes=5, seconds=1)
            state["confirmed_at"] = future.isoformat().replace("+00:00", "Z")
            path.write_text(json.dumps(state), encoding="utf-8")

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "confirmation_timestamp_in_future"
            ):
                load_confirmed_thread_state(path, now=now)

    def test_allows_confirmation_at_exact_future_skew_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime(2026, 12, 29, 12, 0, tzinfo=dt.timezone.utc)
            at_limit = now + dt.timedelta(minutes=5)
            saved = save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(at=at_limit),
                now=now,
            )

            self.assertEqual(load_confirmed_thread_state(path, now=now), saved)

    def test_rejects_naive_or_non_utc_clock_on_save_and_load(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            now = dt.datetime(2026, 12, 29, 12, 0, tzinfo=dt.timezone.utc)
            state_path = root / "confirmed.json"
            save_confirmed_thread_state(
                state_path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(at=now),
                now=now,
            )
            saved_bytes = state_path.read_bytes()
            invalid_clocks = (
                dt.datetime(2026, 12, 29, 12, 0),
                dt.datetime(
                    2026,
                    12,
                    29,
                    13,
                    0,
                    tzinfo=dt.timezone(dt.timedelta(hours=1)),
                ),
            )

            for index, invalid_now in enumerate(invalid_clocks):
                with self.subTest(invalid_now=invalid_now):
                    with self.assertRaisesRegex(
                        ThreadIdentityStateError, "timestamp_must_be_utc"
                    ):
                        load_confirmed_thread_state(state_path, now=invalid_now)

                    rejected_path = root / f"rejected-{index}.json"
                    with self.assertRaisesRegex(
                        ThreadIdentityStateError, "timestamp_must_be_utc"
                    ):
                        save_confirmed_thread_state(
                            rejected_path,
                            thread_id="0123456789abcdef0123456789abcdef",
                            receipt=self.make_receipt(at=now),
                            now=invalid_now,
                        )
                    self.assertFalse(rejected_path.exists())
                    self.assertEqual(state_path.read_bytes(), saved_bytes)

    def test_rejects_stale_receipt_on_save(self):
        with tempfile.TemporaryDirectory() as temp:
            old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=8)
            with self.assertRaisesRegex(ThreadIdentityStateError, "confirmation_receipt_stale"):
                save_confirmed_thread_state(
                    Path(temp) / "thread.json",
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(at=old),
                )

    def test_honors_custom_max_age_boundary_on_load(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime(2026, 12, 29, 12, 0, tzinfo=dt.timezone.utc)
            confirmed_at = now - dt.timedelta(hours=1)
            saved = save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(at=confirmed_at),
                now=now,
            )

            self.assertEqual(
                load_confirmed_thread_state(
                    path, now=now, max_age=dt.timedelta(hours=1)
                ),
                saved,
            )
            with self.assertRaisesRegex(ThreadIdentityStateError, "thread_state_stale"):
                load_confirmed_thread_state(
                    path,
                    now=now,
                    max_age=dt.timedelta(minutes=59, seconds=59),
                )

    def test_rejects_invalid_max_age_on_load(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(),
            )

            invalid_values = (
                dt.timedelta(0),
                dt.timedelta(seconds=-1),
                None,
                1,
            )
            for value in invalid_values:
                with self.subTest(max_age=value):
                    with self.assertRaisesRegex(
                        ThreadIdentityStateError, "invalid_max_age"
                    ):
                        load_confirmed_thread_state(path, max_age=value)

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


    def test_rejects_duplicate_json_keys_in_persisted_state(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(),
            )
            raw = path.read_text(encoding="utf-8")
            original = '"thread_id": "0123456789abcdef0123456789abcdef"'
            duplicate = original + ',' + chr(10) + '  "thread_id": "fedcba9876543210fedcba9876543210"'
            self.assertIn(original, raw)
            path.write_text(raw.replace(original, duplicate, 1), encoding="utf-8")
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "thread_state_duplicate_json_key"
            ):
                load_confirmed_thread_state(path)

    def test_rejects_escaped_duplicate_json_keys_in_persisted_state(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(),
            )
            raw = path.read_text(encoding="utf-8")
            original = '  "thread_id": "0123456789abcdef0123456789abcdef"' + chr(10)
            duplicate = (
                original.replace(chr(10), "," + chr(10), 1)
                + '  "\\u0074hread_id": "fedcba9876543210fedcba9876543210"'
                + chr(10)
            )
            self.assertIn(original, raw)
            path.write_text(raw.replace(original, duplicate, 1), encoding="utf-8")
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "thread_state_duplicate_json_key"
            ):
                load_confirmed_thread_state(path)

    def test_save_refuses_to_overwrite_duplicate_key_state(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime.now(dt.timezone.utc)
            thread_id = "0123456789abcdef0123456789abcdef"
            save_confirmed_thread_state(
                path,
                thread_id=thread_id,
                receipt=self.make_receipt(at=now, event_id="1" * 32),
                now=now,
            )
            raw = path.read_text(encoding="utf-8")
            original = '  "thread_id": "0123456789abcdef0123456789abcdef"' + chr(10)
            duplicate = (
                original.replace(chr(10), "," + chr(10), 1)
                + '  "thread_id": "fedcba9876543210fedcba9876543210"'
                + chr(10)
            )
            self.assertIn(original, raw)
            path.write_text(raw.replace(original, duplicate, 1), encoding="utf-8")
            tampered = path.read_bytes()

            newer = now + dt.timedelta(seconds=1)
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "thread_state_duplicate_json_key"
            ):
                save_confirmed_thread_state(
                    path,
                    thread_id=thread_id,
                    receipt=self.make_receipt(at=newer, event_id="2" * 32),
                    now=newer,
                )

            self.assertEqual(path.read_bytes(), tampered)

    def test_save_refuses_to_overwrite_escaped_duplicate_key_state(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime.now(dt.timezone.utc)
            thread_id = "0123456789abcdef0123456789abcdef"
            save_confirmed_thread_state(
                path,
                thread_id=thread_id,
                receipt=self.make_receipt(at=now, event_id="3" * 32),
                now=now,
            )
            raw = path.read_text(encoding="utf-8")
            original = '  "thread_id": "0123456789abcdef0123456789abcdef"' + chr(10)
            duplicate = (
                original.replace(chr(10), "," + chr(10), 1)
                + '  "\\u0074hread_id": "fedcba9876543210fedcba9876543210"'
                + chr(10)
            )
            self.assertIn(original, raw)
            path.write_text(raw.replace(original, duplicate, 1), encoding="utf-8")
            tampered = path.read_bytes()

            newer = now + dt.timedelta(seconds=1)
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "thread_state_duplicate_json_key"
            ):
                save_confirmed_thread_state(
                    path,
                    thread_id=thread_id,
                    receipt=self.make_receipt(at=newer, event_id="4" * 32),
                    now=newer,
                )

            self.assertEqual(path.read_bytes(), tampered)

    def test_rejects_missing_state(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ThreadIdentityStateError, "thread_state_missing"):
                load_confirmed_thread_state(Path(temp) / "missing.json")

    def test_rejects_symlinked_state_leaf_on_save_and_load(self):
        if os.name == "nt":
            self.skipTest("POSIX symbolic-link leaf behavior is tested on POSIX")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "confirmed.json"
            saved = save_confirmed_thread_state(
                target,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(event_id="a" * 32),
            )
            target_bytes = target.read_bytes()
            linked_leaf = root / "linked-state.json"
            dangling_leaf = root / "dangling-state.json"
            missing_target = root / "not-created.json"

            try:
                linked_leaf.symlink_to(target)
                dangling_leaf.symlink_to(missing_target)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"file symlinks are unavailable on this host: {exc}")

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_path_symlink_rejected"
            ):
                load_confirmed_thread_state(linked_leaf)
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_path_symlink_rejected"
            ):
                save_confirmed_thread_state(
                    linked_leaf,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(event_id="b" * 32),
                )

            # A dangling symlink must be rejected as a link, not mistaken for
            # an absent state file and then followed/created during save.
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_path_symlink_rejected"
            ):
                load_confirmed_thread_state(dangling_leaf)
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_path_symlink_rejected"
            ):
                save_confirmed_thread_state(
                    dangling_leaf,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(event_id="c" * 32),
                )

            self.assertTrue(linked_leaf.is_symlink())
            self.assertTrue(dangling_leaf.is_symlink())
            self.assertFalse(missing_target.exists())
            self.assertEqual(target.read_bytes(), target_bytes)
            self.assertEqual(load_confirmed_thread_state(target), saved)

    def test_rejects_windows_junctioned_parent_on_save_and_load(self):
        if os.name != "nt":
            self.skipTest("Windows junction behavior is tested on Windows only")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            real_parent = root / "real"
            real_parent.mkdir()
            linked_parent = root / "junction"

            command = (
                "$ErrorActionPreference = 'Stop'; "
                + f"New-Item -ItemType Junction -Path '{linked_parent}' "
                + f"-Target '{real_parent}' | Out-Null"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not linked_parent.exists():
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_parent_symlink_rejected"
            ):
                save_confirmed_thread_state(
                    linked_parent / "thread.json",
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(),
                )
            self.assertFalse((real_parent / "thread.json").exists())

            actual_state = real_parent / "existing.json"
            saved = save_confirmed_thread_state(
                actual_state,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(event_id="9" * 32),
            )
            self.assertTrue(actual_state.exists())
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_parent_symlink_rejected"
            ):
                load_confirmed_thread_state(linked_parent / "existing.json")
            self.assertEqual(load_confirmed_thread_state(actual_state), saved)


    def test_rejects_windows_junction_at_state_leaf_on_save_and_load(self):
        if os.name != "nt":
            self.skipTest("Windows junction behavior is tested on Windows only")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            real_target = root / "real-target"
            real_target.mkdir()
            existing_state = real_target / "existing.json"
            saved = save_confirmed_thread_state(
                existing_state,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(event_id="8" * 32),
            )
            junction_leaf = root / "state-junction"
            command = (
                "$ErrorActionPreference = 'Stop'; "
                + f"New-Item -ItemType Junction -Path '{junction_leaf}' "
                + f"-Target '{real_target}' | Out-Null"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not junction_leaf.exists():
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_path_symlink_rejected"
            ):
                save_confirmed_thread_state(
                    junction_leaf,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(event_id="7" * 32),
                )
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "state_path_symlink_rejected"
            ):
                load_confirmed_thread_state(junction_leaf)
            self.assertEqual(load_confirmed_thread_state(existing_state), saved)


    def test_replace_failure_preserves_existing_state_and_cleans_temp_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "thread.json"
            now = dt.datetime(2026, 12, 29, 12, 0, tzinfo=dt.timezone.utc)
            original = save_confirmed_thread_state(
                path,
                thread_id="0123456789abcdef0123456789abcdef",
                receipt=self.make_receipt(at=now, event_id="e" * 32),
                now=now,
            )
            original_bytes = path.read_bytes()

            newer = self.make_receipt(
                at=now + dt.timedelta(seconds=1), event_id="f" * 32
            )
            with patch(
                "thread_identity_state.os.replace",
                side_effect=OSError("simulated atomic replace failure"),
            ):
                with self.assertRaisesRegex(
                    OSError, "simulated atomic replace failure"
                ):
                    save_confirmed_thread_state(
                        path,
                        thread_id="0123456789abcdef0123456789abcdef",
                        receipt=newer,
                        now=now + dt.timedelta(seconds=1),
                    )

            self.assertEqual(path.read_bytes(), original_bytes)
            self.assertEqual(load_confirmed_thread_state(path, now=now), original)
            self.assertEqual(list(path.parent.glob(f".{path.name}.*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
