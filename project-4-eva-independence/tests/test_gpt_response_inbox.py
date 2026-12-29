import datetime as dt
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

from eva_local_bridge import gpt_response_receipt_digest
from gpt_response_inbox import (
    acknowledge_responses,
    load_pending_responses,
    persist_confirmed_thread_identity,
)
from thread_identity_state import (
    ThreadIdentityStateError,
    load_confirmed_thread_state,
)


class GPTResponseInboxTests(unittest.TestCase):
    def make_receipt(self, event_id):
        response = "Continue with the verified test result."
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        return {
            "schema_version": 1,
            "event_id": event_id,
            "thread_id": "0123456789abcdef0123456789abcdef",
            "correlation_id": str(uuid.uuid4()),
            "status": "response_received",
            "recorded_at": now,
            "response_received_at": now,
            "response_sha256": hashlib.sha256(response.encode("utf-8")).hexdigest(),
            "response_text": response,
        }

    def test_loads_verified_response_and_acknowledges_without_deleting(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "c" * 32
            (inbox / f"{event_id}.json").write_text(
                json.dumps(self.make_receipt(event_id)), encoding="utf-8"
            )
            responses, paths = load_pending_responses(inbox)
            self.assertEqual(len(responses), 1)
            self.assertEqual(responses[0]["event_id"], event_id)
            self.assertEqual(responses[0]["thread_id"], "0123456789abcdef0123456789abcdef")
            self.assertEqual(acknowledge_responses(inbox, paths), 1)
            self.assertFalse((inbox / f"{event_id}.json").exists())
            self.assertTrue((inbox / "processed" / f"{event_id}.json").exists())
            self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_accepts_v2_receipt_only_with_valid_full_record_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "9" * 32
            receipt = self.make_receipt(event_id)
            receipt["schema_version"] = 2
            receipt["receipt_sha256"] = gpt_response_receipt_digest(receipt)
            source = inbox / f"{event_id}.json"
            source.write_text(json.dumps(receipt), encoding="utf-8")
            responses, paths = load_pending_responses(inbox)
            self.assertEqual(len(responses), 1)
            self.assertEqual(responses[0]["schema_version"], 2)
            self.assertEqual(responses[0]["receipt_sha256"], receipt["receipt_sha256"])
            self.assertEqual(gpt_response_receipt_digest(responses[0]), receipt["receipt_sha256"])

            # The downstream thread-state provenance gate must also accept the
            # complete v2 receipt and reject a receipt whose digest was stripped.
            state_inbox = inbox / "state-inbox"
            state_inbox.mkdir()
            (state_inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(
                persist_confirmed_thread_identity(state_inbox, inbox / "thread-state.json"),
                1,
            )

            receipt["thread_id"] = "fedcba9876543210fedcba9876543210"
            source.write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(load_pending_responses(inbox), ([], []))

            receipt.pop("receipt_sha256")
            source.write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_rejects_missing_or_malformed_thread_id(self):
        for thread_id in (None, "invalid thread id"):
            with self.subTest(thread_id=thread_id), tempfile.TemporaryDirectory() as temp:
                inbox = Path(temp)
                event_id = "e" * 32
                receipt = self.make_receipt(event_id)
                if thread_id is None:
                    receipt.pop("thread_id")
                else:
                    receipt["thread_id"] = thread_id
                (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")
                self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_rejects_modified_response_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "d" * 32
            receipt = self.make_receipt(event_id)
            receipt["response_sha256"] = "0" * 64
            (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_rejects_duplicate_json_keys_in_legacy_and_v2_receipts(self):
        for version in (1, 2):
            with self.subTest(schema_version=version), tempfile.TemporaryDirectory() as temp:
                inbox = Path(temp)
                event_id = "7" * 32
                receipt = self.make_receipt(event_id)
                receipt["schema_version"] = version
                if version == 2:
                    receipt["receipt_sha256"] = gpt_response_receipt_digest(receipt)

                raw = json.dumps(receipt)
                thread_field = f'"thread_id": "{receipt["thread_id"]}"'
                self.assertIn(thread_field, raw)
                # The last duplicate would win under the default json.loads
                # behavior. Strict parsing must reject the entire receipt.
                raw = raw.replace(
                    thread_field,
                    f'"thread_id": "attacker-controlled", {thread_field}',
                    1,
                )
                (inbox / f"{event_id}.json").write_text(raw, encoding="utf-8")

                self.assertEqual(load_pending_responses(inbox), ([], []))

    def test_rejects_nested_duplicate_keys_and_continues_loading_other_receipts(self):
        for version in (1, 2):
            with self.subTest(schema_version=version), tempfile.TemporaryDirectory() as temp:
                inbox = Path(temp)
                duplicate_id = "8" * 32
                valid_id = "9" * 32
                duplicate = self.make_receipt(duplicate_id)
                duplicate["metadata"] = {"relay": {"source": "trusted"}}
                if version == 2:
                    duplicate["schema_version"] = 2
                    duplicate["receipt_sha256"] = gpt_response_receipt_digest(duplicate)

                raw = json.dumps(duplicate)
                nested_field = '"source": "trusted"'
                self.assertIn(nested_field, raw)
                # Duplicate keys inside a nested object must be rejected too.
                raw = raw.replace(
                    nested_field,
                    '"source": "untrusted", "source": "trusted"',
                    1,
                )
                (inbox / f"{duplicate_id}.json").write_text(raw, encoding="utf-8")

                valid = self.make_receipt(valid_id)
                (inbox / f"{valid_id}.json").write_text(
                    json.dumps(valid), encoding="utf-8"
                )

                responses, paths = load_pending_responses(inbox)
                self.assertEqual([item["event_id"] for item in responses], [valid_id])
                self.assertEqual([path.name for path in paths], [f"{valid_id}.json"])


    def test_persists_confirmed_thread_state_before_acknowledging(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"
            event_id = "a" * 32
            receipt = self.make_receipt(event_id)
            (inbox / f"{event_id}.json").write_text(json.dumps(receipt), encoding="utf-8")

            moved = persist_confirmed_thread_identity(inbox, state_path)

            self.assertEqual(moved, 1)
            state = load_confirmed_thread_state(state_path)
            self.assertEqual(state["thread_id"], receipt["thread_id"])
            self.assertEqual(state["receipt_event_id"], event_id)
            self.assertNotIn("response_text", state)
            self.assertTrue((inbox / "processed" / f"{event_id}.json").is_file())
            self.assertEqual(persist_confirmed_thread_identity(inbox, state_path), 0)

    def test_does_not_acknowledge_receipt_when_state_provenance_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"
            event_id = "b" * 32
            receipt = self.make_receipt(event_id)
            receipt["correlation_id"] = "not-a-uuid"
            source = inbox / f"{event_id}.json"
            source.write_text(json.dumps(receipt), encoding="utf-8")

            with self.assertRaisesRegex(ThreadIdentityStateError, "invalid_receipt_correlation_id"):
                persist_confirmed_thread_identity(inbox, state_path)

            self.assertTrue(source.is_file())
            self.assertFalse(state_path.exists())
            self.assertFalse((inbox / "processed").exists())


    def test_batch_failure_keeps_all_receipts_pending_and_saved_prefix_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"

            first_id = "1" * 32
            second_id = "2" * 32
            first = self.make_receipt(first_id)
            first["response_received_at"] = "2026-12-28T10:00:00+00:00"
            second = self.make_receipt(second_id)
            second["response_received_at"] = "2026-12-28T10:01:00+00:00"
            second["correlation_id"] = "invalid-correlation"

            first_path = inbox / f"{first_id}.json"
            second_path = inbox / f"{second_id}.json"
            first_path.write_text(json.dumps(first), encoding="utf-8")
            second_path.write_text(json.dumps(second), encoding="utf-8")

            with self.assertRaisesRegex(ThreadIdentityStateError, "invalid_receipt_correlation_id"):
                persist_confirmed_thread_identity(inbox, state_path)

            # The valid prefix may be durably saved, but no item in the batch
            # is acknowledged when a later receipt fails provenance validation.
            state = load_confirmed_thread_state(state_path)
            self.assertEqual(state["receipt_event_id"], first_id)
            self.assertTrue(first_path.is_file())
            self.assertTrue(second_path.is_file())
            self.assertFalse((inbox / "processed").exists())

            second["correlation_id"] = str(uuid.uuid4())
            second_path.write_text(json.dumps(second), encoding="utf-8")
            moved = persist_confirmed_thread_identity(inbox, state_path)

            self.assertEqual(moved, 2)
            self.assertTrue((inbox / "processed" / f"{first_id}.json").is_file())
            self.assertTrue((inbox / "processed" / f"{second_id}.json").is_file())
            self.assertEqual(
                load_confirmed_thread_state(state_path)["receipt_event_id"],
                second_id,
            )


    def test_batches_more_than_five_receipts_oldest_first_without_stranding_older_receipts(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"

            event_ids = [letter * 32 for letter in "abcdef"]
            for minute, event_id in enumerate(event_ids):
                receipt = self.make_receipt(event_id)
                # Mix the accepted UTC forms and fractional seconds so ordering
                # is chronological, not merely lexical string ordering.
                receipt["response_received_at"] = [
                    "2026-12-28T10:00:00Z",
                    "2026-12-28T10:00:00.100000+00:00",
                    "2026-12-28T10:00:00.200000Z",
                    "2026-12-28T10:00:00.300000+00:00",
                    "2026-12-28T10:00:00.400000Z",
                    "2026-12-28T10:00:00.500000+00:00",
                ][minute]
                (inbox / f"{event_id}.json").write_text(
                    json.dumps(receipt), encoding="utf-8"
                )

            first_batch = persist_confirmed_thread_identity(inbox, state_path)
            self.assertEqual(first_batch, 5)
            self.assertEqual(
                load_confirmed_thread_state(state_path)["receipt_event_id"],
                event_ids[4],
            )
            self.assertTrue((inbox / f"{event_ids[5]}.json").is_file())

            second_batch = persist_confirmed_thread_identity(inbox, state_path)
            self.assertEqual(second_batch, 1)
            self.assertEqual(
                load_confirmed_thread_state(state_path)["receipt_event_id"],
                event_ids[5],
            )
            self.assertEqual(
                len(list((inbox / "processed").glob("*.json"))),
                6,
            )
            self.assertEqual(load_pending_responses(inbox), ([], []))


    def test_invalid_or_non_utc_timestamp_keeps_entire_batch_pending(self):
        cases = (
            ("not-a-timestamp", "invalid_confirmation_timestamp"),
            ("2026-12-28T10:00:00+01:00", "timestamp_must_be_utc"),
            # RFC 3339 -00:00 denotes an unknown local offset, not UTC.
            ("2026-12-28T10:00:00-00:00", "timestamp_must_be_utc"),
        )
        for invalid_timestamp, expected_error in cases:
            with self.subTest(timestamp=invalid_timestamp), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                inbox = root / "inbox"
                inbox.mkdir()
                state_path = root / "state" / "thread.json"

                valid_id = "3" * 32
                invalid_id = "4" * 32
                valid = self.make_receipt(valid_id)
                valid["response_received_at"] = "2026-12-28T10:00:00Z"
                invalid = self.make_receipt(invalid_id)
                invalid["response_received_at"] = invalid_timestamp

                valid_path = inbox / f"{valid_id}.json"
                invalid_path = inbox / f"{invalid_id}.json"
                valid_path.write_text(json.dumps(valid), encoding="utf-8")
                invalid_path.write_text(json.dumps(invalid), encoding="utf-8")

                with self.assertRaisesRegex(ThreadIdentityStateError, expected_error):
                    persist_confirmed_thread_identity(inbox, state_path)

                self.assertTrue(valid_path.is_file())
                self.assertTrue(invalid_path.is_file())
                self.assertFalse(state_path.exists())
                self.assertFalse((inbox / "processed").exists())


    def test_invalid_timestamp_after_five_receipts_keeps_entire_inbox_pending(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"

            event_ids = [letter * 32 for letter in "abcdef"]
            for index, event_id in enumerate(event_ids):
                receipt = self.make_receipt(event_id)
                receipt["response_received_at"] = (
                    "not-a-timestamp"
                    if index == 5
                    else f"2026-12-28T10:0{index}:00Z"
                )
                (inbox / f"{event_id}.json").write_text(
                    json.dumps(receipt), encoding="utf-8"
                )

            # The sixth receipt is outside the five-item processing limit.
            # It must still be validated before chronological selection; an
            # invalid timestamp must not allow a partial state write or ack.
            with self.assertRaisesRegex(
                ThreadIdentityStateError, "invalid_confirmation_timestamp"
            ):
                persist_confirmed_thread_identity(inbox, state_path)

            self.assertEqual(
                sorted(path.name for path in inbox.glob("*.json")),
                [f"{event_id}.json" for event_id in event_ids],
            )
            self.assertFalse(state_path.exists())
            self.assertFalse((inbox / "processed").exists())


    def test_unknown_offset_after_five_receipts_keeps_entire_inbox_pending(self):
        for schema_version in (1, 2):
            with self.subTest(schema_version=schema_version), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                inbox = root / "inbox"
                inbox.mkdir()
                state_path = root / "state" / "thread.json"

                event_ids = [letter * 32 for letter in "abcdef"]
                for index, event_id in enumerate(event_ids):
                    receipt = self.make_receipt(event_id)
                    if schema_version == 2:
                        receipt["schema_version"] = 2
                    receipt["response_received_at"] = (
                        "2026-12-28T10:00:00-00:00"
                        if index == 5
                        else f"2026-12-28T10:0{index}:00Z"
                    )
                    if schema_version == 2:
                        receipt["receipt_sha256"] = gpt_response_receipt_digest(receipt)
                    (inbox / f"{event_id}.json").write_text(
                        json.dumps(receipt), encoding="utf-8"
                    )

                # The unknown-offset receipt is sixth, beyond the five-item
                # processing limit, but validation must still reject the batch.
                with self.assertRaisesRegex(
                    ThreadIdentityStateError, "timestamp_must_be_utc"
                ):
                    persist_confirmed_thread_identity(inbox, state_path)

                self.assertEqual(
                    sorted(path.name for path in inbox.glob("*.json")),
                    [f"{event_id}.json" for event_id in event_ids],
                )
                self.assertFalse(state_path.exists())
                self.assertFalse((inbox / "processed").exists())


    def test_v2_invalid_or_non_utc_timestamp_keeps_entire_batch_pending(self):
        cases = (
            ("not-a-timestamp", "invalid_confirmation_timestamp"),
            ("2026-12-28T10:00:00", "timestamp_must_be_utc"),
            ("2026-12-28T10:00:00+01:00", "timestamp_must_be_utc"),
            # RFC 3339 -00:00 denotes an unknown local offset, not UTC.
            ("2026-12-28T10:00:00-00:00", "timestamp_must_be_utc"),
        )
        for invalid_timestamp, expected_error in cases:
            with self.subTest(timestamp=invalid_timestamp), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                inbox = root / "inbox"
                inbox.mkdir()
                state_path = root / "state" / "thread.json"

                valid_id, invalid_id = "c" * 32, "d" * 32
                valid = self.make_receipt(valid_id)
                valid["schema_version"] = 2
                valid["response_received_at"] = "2026-12-28T10:00:00Z"
                valid["receipt_sha256"] = gpt_response_receipt_digest(valid)

                invalid = self.make_receipt(invalid_id)
                invalid["schema_version"] = 2
                invalid["response_received_at"] = invalid_timestamp
                invalid["receipt_sha256"] = gpt_response_receipt_digest(invalid)

                valid_path = inbox / f"{valid_id}.json"
                invalid_path = inbox / f"{invalid_id}.json"
                valid_path.write_text(json.dumps(valid), encoding="utf-8")
                invalid_path.write_text(json.dumps(invalid), encoding="utf-8")

                with self.assertRaisesRegex(ThreadIdentityStateError, expected_error):
                    persist_confirmed_thread_identity(inbox, state_path)

                self.assertTrue(valid_path.is_file())
                self.assertTrue(invalid_path.is_file())
                self.assertFalse(state_path.exists())
                self.assertFalse((inbox / "processed").exists())


    def test_v2_invalid_timestamp_after_five_receipts_keeps_entire_inbox_pending(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"

            event_ids = [letter * 32 for letter in "abcdef"]
            for index, event_id in enumerate(event_ids):
                receipt = self.make_receipt(event_id)
                receipt["schema_version"] = 2
                receipt["response_received_at"] = (
                    "not-a-timestamp"
                    if index == 5
                    else f"2026-12-28T10:0{index}:00Z"
                )
                receipt["receipt_sha256"] = gpt_response_receipt_digest(receipt)
                (inbox / f"{event_id}.json").write_text(
                    json.dumps(receipt), encoding="utf-8"
                )

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "invalid_confirmation_timestamp"
            ):
                persist_confirmed_thread_identity(inbox, state_path)

            self.assertEqual(
                sorted(path.name for path in inbox.glob("*.json")),
                [f"{event_id}.json" for event_id in event_ids],
            )
            self.assertFalse(state_path.exists())
            self.assertFalse((inbox / "processed").exists())


    def test_equal_confirmation_timestamps_fail_closed_and_recover_after_correction(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"

            first_id = "a" * 32
            second_id = "b" * 32
            first = self.make_receipt(first_id)
            second = self.make_receipt(second_id)
            first["response_received_at"] = "2026-12-28T11:00:00Z"
            second["response_received_at"] = "2026-12-28T11:00:00+00:00"

            first_path = inbox / f"{first_id}.json"
            second_path = inbox / f"{second_id}.json"
            first_path.write_text(json.dumps(first), encoding="utf-8")
            second_path.write_text(json.dumps(second), encoding="utf-8")

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "equal_time_confirmation_conflict"
            ):
                persist_confirmed_thread_identity(
                    inbox, state_path,
                    now=dt.datetime(2026, 12, 28, 12, 0, tzinfo=dt.timezone.utc),
                )

            # The first receipt is durably saved, but neither source receipt is
            # acknowledged while the second receipt conflicts at equal time.
            self.assertEqual(
                load_confirmed_thread_state(
                    state_path,
                    now=dt.datetime(2026, 12, 28, 12, 0, tzinfo=dt.timezone.utc),
                )["receipt_event_id"],
                first_id,
            )
            self.assertTrue(first_path.is_file())
            self.assertTrue(second_path.is_file())
            self.assertFalse((inbox / "processed").exists())

            # Correct the second confirmation time and replay the whole batch.
            second["response_received_at"] = "2026-12-28T11:00:01Z"
            second_path.write_text(json.dumps(second), encoding="utf-8")
            moved = persist_confirmed_thread_identity(
                inbox, state_path,
                now=dt.datetime(2026, 12, 28, 12, 0, tzinfo=dt.timezone.utc),
            )

            self.assertEqual(moved, 2)
            self.assertEqual(
                load_confirmed_thread_state(
                    state_path,
                    now=dt.datetime(2026, 12, 28, 12, 0, tzinfo=dt.timezone.utc),
                )["receipt_event_id"],
                second_id,
            )
            self.assertTrue((inbox / "processed" / f"{first_id}.json").is_file())
            self.assertTrue((inbox / "processed" / f"{second_id}.json").is_file())
            self.assertEqual(load_pending_responses(inbox), ([], []))


    def test_rejects_linked_processed_directory_without_acknowledging(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            event_id = "f" * 32
            source = inbox / f"{event_id}.json"
            source.write_text(json.dumps(self.make_receipt(event_id)), encoding="utf-8")
            processed = inbox / "processed"

            with mock.patch(
                "gpt_response_inbox._is_symlink_or_junction",
                side_effect=lambda path: Path(path) == processed,
            ):
                with self.assertRaisesRegex(
                    ValueError, "processed_response_directory_link_rejected"
                ):
                    acknowledge_responses(inbox, [source])

            self.assertTrue(source.is_file())
            self.assertFalse(processed.exists())


    def test_rejects_windows_junction_processed_directory(self):
        if os.name != "nt":
            self.skipTest("Windows junction behavior is tested on Windows only")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            target = root / "redirected"
            target.mkdir()
            processed = inbox / "processed"
            command = (
                "$ErrorActionPreference = 'Stop'; "
                + f"New-Item -ItemType Junction -Path '{processed}' "
                + f"-Target '{target}' | Out-Null"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not processed.exists():
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")

            event_id = "9" * 32
            source = inbox / f"{event_id}.json"
            source.write_text(json.dumps(self.make_receipt(event_id)), encoding="utf-8")

            with self.assertRaisesRegex(
                ValueError, "processed_response_directory_link_rejected"
            ):
                acknowledge_responses(inbox, [source])

            self.assertTrue(source.is_file())
            self.assertFalse((target / source.name).exists())


    def test_rejects_linked_inbox_directory_before_reading(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp) / "inbox"
            inbox.mkdir()

            with mock.patch(
                "gpt_response_inbox._is_symlink_or_junction",
                side_effect=lambda path: Path(path) == inbox,
            ):
                with self.assertRaisesRegex(
                    ValueError, "response_inbox_path_link_rejected"
                ):
                    load_pending_responses(inbox)


    def test_rejects_linked_receipt_file_before_reading(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "7" * 32
            source = inbox / f"{event_id}.json"
            source.write_text(json.dumps(self.make_receipt(event_id)), encoding="utf-8")

            with mock.patch(
                "gpt_response_inbox._is_symlink_or_junction",
                side_effect=lambda path: Path(path) == source,
            ):
                with self.assertRaisesRegex(
                    ValueError, "response_inbox_path_link_rejected"
                ):
                    load_pending_responses(inbox)


    def test_rejects_linked_receipt_before_acknowledgement(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            event_id = "8" * 32
            source = inbox / f"{event_id}.json"
            source.write_text(json.dumps(self.make_receipt(event_id)), encoding="utf-8")

            with mock.patch(
                "gpt_response_inbox._is_symlink_or_junction",
                side_effect=lambda path: Path(path) == source,
            ):
                with self.assertRaisesRegex(
                    ValueError, "response_inbox_path_link_rejected"
                ):
                    acknowledge_responses(inbox, [source])

            self.assertTrue(source.is_file())
            self.assertFalse((inbox / "processed").exists())


    def test_rejects_linked_processed_receipt_target_before_acknowledgement(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            processed = inbox / "processed"
            processed.mkdir()
            event_id = "a" * 32
            source = inbox / f"{event_id}.json"
            target = processed / source.name
            source.write_text(json.dumps(self.make_receipt(event_id)), encoding="utf-8")

            with mock.patch(
                "gpt_response_inbox._is_symlink_or_junction",
                side_effect=lambda path: Path(path) == target,
            ):
                with self.assertRaisesRegex(
                    ValueError, "response_inbox_path_link_rejected"
                ):
                    acknowledge_responses(inbox, [source])

            self.assertTrue(source.is_file())
            self.assertFalse(target.exists())


    def test_rejects_real_symlinked_processed_receipt_target_before_reading(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            processed = inbox / "processed"
            processed.mkdir(parents=True)
            external = root / "external-receipt.json"
            external.write_text("outside inbox", encoding="utf-8")

            event_id = "b" * 32
            source = inbox / f"{event_id}.json"
            target = processed / source.name
            source.write_text(json.dumps(self.make_receipt(event_id)), encoding="utf-8")
            try:
                target.symlink_to(external)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"file symlinks unavailable on this runner: {exc}")

            with self.assertRaisesRegex(
                ValueError, "response_inbox_path_link_rejected"
            ):
                acknowledge_responses(inbox, [source])

            self.assertTrue(source.is_file())
            self.assertTrue(target.is_symlink())
            self.assertEqual(external.read_text(encoding="utf-8"), "outside inbox")


    def test_rejects_real_symlinked_inbox_root_before_reading(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            external = root / "external-inbox"
            external.mkdir()
            (external / f"{'c' * 32}.json").write_text(
                json.dumps(self.make_receipt("c" * 32)), encoding="utf-8"
            )
            inbox = root / "inbox"
            try:
                inbox.symlink_to(external, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks unavailable on this runner: {exc}")

            with self.assertRaisesRegex(
                ValueError, "response_inbox_path_link_rejected"
            ):
                load_pending_responses(inbox)

            self.assertTrue(inbox.is_symlink())
            self.assertTrue((external / f"{'c' * 32}.json").is_file())


    def test_rejects_real_symlinked_receipt_before_reading(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            external = root / "external-receipt.json"
            receipt_text = json.dumps(self.make_receipt("d" * 32))
            external.write_text(receipt_text, encoding="utf-8")
            source = inbox / f"{'d' * 32}.json"
            try:
                source.symlink_to(external)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"file symlinks unavailable on this runner: {exc}")

            with self.assertRaisesRegex(
                ValueError, "response_inbox_path_link_rejected"
            ):
                load_pending_responses(inbox)

            self.assertTrue(source.is_symlink())
            self.assertEqual(external.read_text(encoding="utf-8"), receipt_text)


    def test_rejects_windows_junction_inbox_root_before_reading(self):
        if os.name != "nt":
            self.skipTest("Windows junction behavior is tested on Windows only")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            external = root / "external-inbox"
            external.mkdir()
            event_id = "e" * 32
            receipt = self.make_receipt(event_id)
            receipt_text = json.dumps(receipt)
            external_receipt = external / f"{event_id}.json"
            external_receipt.write_text(receipt_text, encoding="utf-8")
            inbox = root / "inbox"
            command = (
                "$ErrorActionPreference = 'Stop'; "
                + f"New-Item -ItemType Junction -Path '{inbox}' "
                + f"-Target '{external}' | Out-Null"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not inbox.exists():
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")

            with self.assertRaisesRegex(
                ValueError, "response_inbox_path_link_rejected"
            ):
                load_pending_responses(inbox)

            self.assertTrue(inbox.exists())
            self.assertEqual(external_receipt.read_text(encoding="utf-8"), receipt_text)
            self.assertEqual(list(external.glob("*.json")), [external_receipt])


    def test_rejects_real_symlinked_ancestor_before_reading(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            external_parent = root / "external-parent"
            external_inbox = external_parent / "inbox"
            external_inbox.mkdir(parents=True)
            event_id = "f" * 32
            receipt_text = json.dumps(self.make_receipt(event_id))
            external_receipt = external_inbox / f"{event_id}.json"
            external_receipt.write_text(receipt_text, encoding="utf-8")

            linked_parent = root / "linked-parent"
            try:
                linked_parent.symlink_to(external_parent, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks unavailable on this runner: {exc}")

            inbox = linked_parent / "inbox"
            with self.assertRaisesRegex(
                ValueError, "response_inbox_path_link_rejected"
            ):
                load_pending_responses(inbox)

            self.assertTrue(linked_parent.is_symlink())
            self.assertEqual(external_receipt.read_text(encoding="utf-8"), receipt_text)
            self.assertEqual(list(external_inbox.glob("*.json")), [external_receipt])


    def test_rejects_windows_junction_ancestor_before_reading(self):
        if os.name != "nt":
            self.skipTest("Windows junction behavior is tested on Windows only")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            external_parent = root / "external-parent"
            external_inbox = external_parent / "inbox"
            external_inbox.mkdir(parents=True)
            event_id = "9" * 32
            receipt_text = json.dumps(self.make_receipt(event_id))
            external_receipt = external_inbox / f"{event_id}.json"
            external_receipt.write_text(receipt_text, encoding="utf-8")

            linked_parent = root / "linked-parent"
            command = (
                "$ErrorActionPreference = 'Stop'; "
                + f"New-Item -ItemType Junction -Path '{linked_parent}' "
                + f"-Target '{external_parent}' | Out-Null"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not linked_parent.exists():
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")

            inbox = linked_parent / "inbox"
            with self.assertRaisesRegex(
                ValueError, "response_inbox_path_link_rejected"
            ):
                load_pending_responses(inbox)

            self.assertTrue(linked_parent.exists())
            self.assertEqual(external_receipt.read_text(encoding="utf-8"), receipt_text)
            self.assertEqual(list(external_inbox.glob("*.json")), [external_receipt])


    def test_rejects_real_symlinked_ancestor_before_acknowledging(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            external_parent = root / "external-parent"
            external_inbox = external_parent / "inbox"
            external_inbox.mkdir(parents=True)
            event_id = "a" * 32
            receipt_text = json.dumps(self.make_receipt(event_id))
            external_receipt = external_inbox / f"{event_id}.json"
            external_receipt.write_text(receipt_text, encoding="utf-8")

            linked_parent = root / "linked-parent"
            try:
                linked_parent.symlink_to(external_parent, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks unavailable on this runner: {exc}")

            inbox = linked_parent / "inbox"
            source = inbox / f"{event_id}.json"
            with self.assertRaisesRegex(
                ValueError, "response_inbox_path_link_rejected"
            ):
                acknowledge_responses(inbox, [source])

            self.assertTrue(linked_parent.is_symlink())
            self.assertEqual(external_receipt.read_text(encoding="utf-8"), receipt_text)
            self.assertFalse((external_inbox / "processed").exists())
            self.assertEqual(list(external_inbox.glob("*.json")), [external_receipt])


    def test_rejects_windows_junction_ancestor_before_acknowledging(self):
        if os.name != "nt":
            self.skipTest("Windows junction behavior is tested on Windows only")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            external_parent = root / "external-parent"
            external_inbox = external_parent / "inbox"
            external_inbox.mkdir(parents=True)
            event_id = "b" * 32
            receipt_text = json.dumps(self.make_receipt(event_id))
            external_receipt = external_inbox / f"{event_id}.json"
            external_receipt.write_text(receipt_text, encoding="utf-8")

            linked_parent = root / "linked-parent"
            command = (
                "$ErrorActionPreference = 'Stop'; "
                + f"New-Item -ItemType Junction -Path '{linked_parent}' "
                + f"-Target '{external_parent}' | Out-Null"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not linked_parent.exists():
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")

            inbox = linked_parent / "inbox"
            source = inbox / f"{event_id}.json"
            with self.assertRaisesRegex(
                ValueError, "response_inbox_path_link_rejected"
            ):
                acknowledge_responses(inbox, [source])

            self.assertTrue(linked_parent.exists())
            self.assertEqual(external_receipt.read_text(encoding="utf-8"), receipt_text)
            self.assertFalse((external_inbox / "processed").exists())
            self.assertEqual(list(external_inbox.glob("*.json")), [external_receipt])


    def test_rejects_windows_junction_inbox_root_before_acknowledging(self):
        if os.name != "nt":
            self.skipTest("Windows junction behavior is tested on Windows only")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            external = root / "external-inbox"
            external.mkdir()
            event_id = "c" * 32
            receipt_text = json.dumps(self.make_receipt(event_id))
            external_receipt = external / f"{event_id}.json"
            external_receipt.write_text(receipt_text, encoding="utf-8")

            inbox = root / "inbox"
            command = (
                "$ErrorActionPreference = 'Stop'; "
                + f"New-Item -ItemType Junction -Path '{inbox}' "
                + f"-Target '{external}' | Out-Null"
            )
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not inbox.exists():
                self.skipTest(f"junction creation unavailable: {result.stderr or result.stdout}")

            source = inbox / f"{event_id}.json"
            with self.assertRaisesRegex(
                ValueError, "response_inbox_path_link_rejected"
            ):
                acknowledge_responses(inbox, [source])

            self.assertTrue(inbox.exists())
            self.assertEqual(external_receipt.read_text(encoding="utf-8"), receipt_text)
            self.assertFalse((external / "processed").exists())
            self.assertEqual(list(external.glob("*.json")), [external_receipt])


    def test_persists_only_the_exact_receipts_consumed_by_the_model(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"
            first_id, second_id = "5" * 32, "6" * 32
            first = self.make_receipt(first_id)
            second = self.make_receipt(second_id)
            first["response_received_at"] = "2026-12-28T10:00:00Z"
            second["response_received_at"] = "2026-12-28T10:01:00Z"
            first_path, second_path = inbox / f"{first_id}.json", inbox / f"{second_id}.json"
            first_path.write_text(json.dumps(first), encoding="utf-8")
            second_path.write_text(json.dumps(second), encoding="utf-8")

            loaded, paths = load_pending_responses(inbox)
            self.assertEqual([item["event_id"] for item in loaded], [first_id, second_id])
            moved = persist_confirmed_thread_identity(
                inbox, state_path, paths=[paths[0]], expected_responses=[loaded[0]]
            )

            self.assertEqual(moved, 1)
            self.assertEqual(load_confirmed_thread_state(state_path)["receipt_event_id"], first_id)
            self.assertTrue((inbox / "processed" / f"{first_id}.json").is_file())
            self.assertTrue(second_path.is_file())
            self.assertFalse((inbox / "processed" / f"{second_id}.json").exists())

    def test_does_not_persist_or_acknowledge_a_receipt_changed_after_loading(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            inbox.mkdir()
            state_path = root / "state" / "thread.json"
            event_id = "7" * 32
            receipt = self.make_receipt(event_id)
            source = inbox / f"{event_id}.json"
            source.write_text(json.dumps(receipt), encoding="utf-8")
            loaded, paths = load_pending_responses(inbox)

            changed = dict(receipt)
            changed["response_text"] = "A different response after the model read it."
            changed["response_sha256"] = hashlib.sha256(
                changed["response_text"].encode("utf-8")
            ).hexdigest()
            source.write_text(json.dumps(changed), encoding="utf-8")

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "response_receipt_changed_after_load"
            ):
                persist_confirmed_thread_identity(
                    inbox, state_path, paths=paths, expected_responses=loaded
                )
            self.assertTrue(source.is_file())
            self.assertFalse(state_path.exists())
            self.assertFalse((inbox / "processed").exists())


    def test_rejects_nonstandard_json_constants_and_continues_loading_other_receipts(self):
        for version in (1, 2):
            for token in ("NaN", "Infinity", "-Infinity"):
                with self.subTest(schema_version=version, token=token), tempfile.TemporaryDirectory() as temp:
                    inbox = Path(temp)
                    invalid_id = "a" * 32
                    valid_id = "b" * 32
                    invalid = self.make_receipt(invalid_id)
                    invalid["metadata"] = {"measurement": "finite"}
                    if version == 2:
                        invalid["schema_version"] = 2
                        invalid["receipt_sha256"] = gpt_response_receipt_digest(invalid)

                    raw = json.dumps(invalid)
                    raw = raw.replace(
                        '"measurement": "finite"',
                        f'"measurement": {token}',
                        1,
                    )
                    (inbox / f"{invalid_id}.json").write_text(raw, encoding="utf-8")

                    valid = self.make_receipt(valid_id)
                    (inbox / f"{valid_id}.json").write_text(
                        json.dumps(valid), encoding="utf-8"
                    )
                    responses, paths = load_pending_responses(inbox)
                    self.assertEqual([item["event_id"] for item in responses], [valid_id])
                    self.assertEqual([path.name for path in paths], [f"{valid_id}.json"])


    def test_rejects_lone_surrogate_and_continues_loading_other_receipts(self):
        for version in (1, 2):
            with self.subTest(schema_version=version), tempfile.TemporaryDirectory() as temp:
                inbox = Path(temp)
                invalid_id = "c" * 32
                valid_id = "d" * 32
                invalid = self.make_receipt(invalid_id)
                if version == 2:
                    invalid["schema_version"] = 2
                    invalid["receipt_sha256"] = gpt_response_receipt_digest(invalid)

                raw = json.dumps(invalid).replace(
                    '"response_text": "Continue with the verified test result."',
                    '"response_text": "\\ud800"',
                    1,
                )
                (inbox / f"{invalid_id}.json").write_text(raw, encoding="utf-8")

                valid = self.make_receipt(valid_id)
                (inbox / f"{valid_id}.json").write_text(
                    json.dumps(valid), encoding="utf-8"
                )

                responses, paths = load_pending_responses(inbox)
                self.assertEqual([item["event_id"] for item in responses], [valid_id])
                self.assertEqual([path.name for path in paths], [f"{valid_id}.json"])


    def test_skips_invalid_utf8_receipt_and_continues_loading_other_receipts(self):
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp)
            invalid_id = "e" * 32
            valid_id = "f" * 32
            (inbox / f"{invalid_id}.json").write_bytes(
                b'{"event_id":"' + invalid_id.encode("ascii")
                + b'","response_text":"' + bytes([0xFF]) + b'"}'
            )

            valid = self.make_receipt(valid_id)
            (inbox / f"{valid_id}.json").write_text(
                json.dumps(valid), encoding="utf-8"
            )

            responses, paths = load_pending_responses(inbox)
            self.assertEqual([item["event_id"] for item in responses], [valid_id])
            self.assertEqual([path.name for path in paths], [f"{valid_id}.json"])


if __name__ == "__main__":
    unittest.main()
