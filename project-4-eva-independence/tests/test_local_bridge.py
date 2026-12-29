import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from response_temp_file import ResponseTempFile
from eva_local_bridge import (
    ALLOWED_OPERATIONS,
    BridgeError,
    run_operation,
    validate_task,
    validate_handoff_event,
    Relay,
)


class LocalBridgeValidationTests(unittest.TestCase):
    def make_task(self, **overrides):
        now = dt.datetime.now(dt.timezone.utc)
        task = {
            "schema_version": 1,
            "task_id": "a" * 32,
            "created_at": now.isoformat(),
            "expires_at": (now + dt.timedelta(minutes=10)).isoformat(),
            "operation": "health_check",
            "parameters": {},
        }
        task.update(overrides)
        return json.dumps(task)

    def test_accepts_well_formed_allowlisted_task(self):
        task = validate_task(self.make_task())
        self.assertEqual(task["operation"], "health_check")

    def test_rejects_duplicate_json_keys_in_task(self):
        raw = self.make_task().replace(
            '"schema_version": 1',
            '"schema_version": 1, "schema_version": 1',
            1,
        )
        with self.assertRaisesRegex(BridgeError, "invalid_json"):
            validate_task(raw)

    def test_rejects_non_finite_json_numbers_in_task(self):
        raw = self.make_task().replace('"parameters": {}', '"parameters": {"x": 1e999}')
        with self.assertRaisesRegex(BridgeError, "invalid_json"):
            validate_task(raw)

    def test_rejects_duplicate_nested_keys_in_handoff_event(self):
        from development_handoff import build_handoff_event
        event = build_handoff_event({
            "task_id": "strict-json-test", "objective": "Verify parser",
            "summary": "Unit test passed", "status": "completed",
            "completed_steps": 1,
        })
        raw = json.dumps(event).replace(
            '"summary": "Unit test passed"',
            '"summary": "Unit test passed", "summary": "Unit test passed"',
            1,
        )
        with self.assertRaisesRegex(BridgeError, "invalid_handoff_json"):
            validate_handoff_event(raw)

    def test_rejects_excessive_json_nesting(self):
        raw = '{"nested":' + ('[' * 257) + '0' + (']' * 257) + '}'
        from eva_local_bridge import _strict_json_object
        with self.assertRaisesRegex(BridgeError, "invalid_json"):
            _strict_json_object(raw, "invalid_json")

    def test_rejects_arbitrary_shell_operation(self):
        with self.assertRaisesRegex(BridgeError, "operation_not_allowed"):
            validate_task(self.make_task(operation="shell"))

    def test_rejects_any_remote_parameters(self):
        with self.assertRaisesRegex(BridgeError, "parameters_not_supported"):
            validate_task(self.make_task(parameters={"command": "whoami"}))

    def test_rejects_extra_schema_fields(self):
        with self.assertRaisesRegex(BridgeError, "invalid_task_schema"):
            validate_task(self.make_task(command="whoami"))

    def test_rejects_path_traversal_task_id(self):
        with self.assertRaisesRegex(BridgeError, "invalid_task_id"):
            validate_task(self.make_task(task_id="../results/escape"))

    def test_rejects_expiry_before_creation(self):
        now = dt.datetime.now(dt.timezone.utc)
        with self.assertRaisesRegex(BridgeError, "invalid_task_time_order"):
            validate_task(self.make_task(
                created_at=(now + dt.timedelta(minutes=2)).isoformat(),
                expires_at=(now + dt.timedelta(minutes=1)).isoformat(),
            ))

    def test_rejects_expired_task(self):
        old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=2)
        with self.assertRaisesRegex(BridgeError, "task_expired"):
            validate_task(self.make_task(
                created_at=(old - dt.timedelta(minutes=10)).isoformat(),
                expires_at=old.isoformat(),
            ))

    def test_rejects_naive_timestamps(self):
        with self.assertRaisesRegex(BridgeError, "timestamp_must_be_timezone_aware"):
            validate_task(self.make_task(created_at="2026-12-24T12:00:00"))


    def test_accepts_well_formed_handoff_event(self):
        from development_handoff import build_handoff_event
        event = build_handoff_event({
            "task_id": "test-123", "objective": "Verify handoff",
            "summary": "Unit test passed", "status": "completed",
            "completed_steps": 1,
        })
        parsed = validate_handoff_event(json.dumps(event))
        self.assertEqual(parsed["event_id"], event["event_id"])

    def test_rejects_handoff_event_with_extra_or_sensitive_fields(self):
        from development_handoff import build_handoff_event
        event = build_handoff_event({
            "task_id": "test-456", "objective": "Verify handoff",
            "summary": "Unit test passed", "status": "completed",
            "completed_steps": 1,
        })
        event["task"]["raw_output"] = "private"
        with self.assertRaisesRegex(BridgeError, "invalid_handoff_task"):
            validate_handoff_event(json.dumps(event))
        event["task"].pop("raw_output")
        event["task"]["summary"] = "password=not-for-sharing"
        with self.assertRaisesRegex(BridgeError, "sensitive_handoff_content"):
            validate_handoff_event(json.dumps(event))

    def test_rejects_expired_handoff_event_by_default(self):
        from development_handoff import build_handoff_event
        old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)
        event = build_handoff_event({
            "task_id": "test-789", "objective": "Verify handoff",
            "summary": "Unit test passed", "status": "completed",
            "completed_steps": 1,
        }, now=old)
        with self.assertRaisesRegex(BridgeError, "handoff_expired"):
            validate_handoff_event(json.dumps(event))

    def test_allows_structurally_valid_expired_event_for_consumer_classification(self):
        from development_handoff import build_handoff_event
        old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)
        event = build_handoff_event({
            "task_id": "test-789-allow-expired", "objective": "Verify handoff",
            "summary": "Unit test passed", "status": "completed",
            "completed_steps": 1,
        }, now=old)
        parsed = validate_handoff_event(json.dumps(event), allow_expired=True)
        self.assertEqual(parsed["event_id"], event["event_id"])


    def test_accepts_strict_file_install_task_shape(self):
        params = {
            "relative_path": "src/example.py",
            "content_base64": "cHJpbnQoJ29rJyk=",
            "sha256": "a" * 64,
        }
        task = validate_task(self.make_task(schema_version=2, operation="file_install", parameters=params))
        self.assertEqual(task["operation"], "file_install")

    def test_rejects_extra_powershell_task_parameters(self):
        params = {
            "script_base64": "V3JpdGUtT3V0cHV0ICdvayc=",
            "sha256": "a" * 64,
            "timeout_seconds": 10,
            "run_as_admin": True,
        }
        with self.assertRaisesRegex(BridgeError, "invalid_powershell_schema"):
            validate_task(self.make_task(schema_version=2, operation="powershell_exec", parameters=params))

    def test_accepts_powershell_timeout_at_600_seconds(self):
        params = {
            "script_base64": "Vw==",
            "sha256": "a" * 64,
            "timeout_seconds": 600,
        }
        task = validate_task(self.make_task(
            schema_version=2, operation="powershell_exec", parameters=params,
        ))
        self.assertEqual(task["parameters"]["timeout_seconds"], 600)

    def test_rejects_powershell_timeout_above_600_seconds(self):
        params = {
            "script_base64": "Vw==",
            "sha256": "a" * 64,
            "timeout_seconds": 601,
        }
        with self.assertRaisesRegex(BridgeError, "invalid_timeout"):
            validate_task(self.make_task(
                schema_version=2, operation="powershell_exec", parameters=params,
            ))

    def test_rejects_unlisted_desktop_actions(self):
        with self.assertRaisesRegex(BridgeError, "desktop_action_not_allowed"):
            validate_task(self.make_task(
                schema_version=2,
                operation="desktop_action",
                parameters={"action": "screenshot_and_upload"},
            ))

    def test_accepts_new_chatgpt_window_and_send_desktop_action(self):
        task = validate_task(self.make_task(
            schema_version=2,
            operation="desktop_action",
            parameters={
                "action": "open_new_chatgpt_window_and_send",
                "text": "EVA test: novi prozor, tekst i Enter.",
            },
        ))
        self.assertEqual(
            task["parameters"]["action"],
            "open_new_chatgpt_window_and_send",
        )



    def test_accepts_existing_chatgpt_thread_continuation_action(self):
        task = validate_task(self.make_task(
            schema_version=2,
            operation="desktop_action",
            parameters={
                "action": "continue_existing_chatgpt_thread_and_send",
                "text": "Nastavi postojeći razgovor.",
                "expected_thread_id": "0123456789abcdef0123456789abcdef",
            },
        ))
        self.assertEqual(
            task["parameters"]["action"],
            "continue_existing_chatgpt_thread_and_send",
        )

    def test_rejects_extra_parameters_for_existing_thread_action(self):
        with self.assertRaisesRegex(BridgeError, "desktop_action_not_allowed"):
            validate_task(self.make_task(
                schema_version=2,
                operation="desktop_action",
                parameters={
                    "action": "continue_existing_chatgpt_thread_and_send",
                    "text": "Nastavi postojeći razgovor.",
                    "expected_thread_id": "0123456789abcdef0123456789abcdef",
                    "new_window": True,
                },
            ))

    def test_rejects_extra_parameters_for_new_chatgpt_window_action(self):
        with self.assertRaisesRegex(BridgeError, "desktop_action_not_allowed"):
            validate_task(self.make_task(
                schema_version=2,
                operation="desktop_action",
                parameters={
                    "action": "open_new_chatgpt_window_and_send",
                    "text": "EVA test",
                    "url": "https://example.com",
                },
            ))


    def test_rejects_new_capability_under_protocol_v1(self):
        params = {
            "relative_path": "src/example.py",
            "content_base64": "cHJpbnQoJ29rJyk=",
            "sha256": "a" * 64,
        }
        with self.assertRaisesRegex(BridgeError, "capability_requires_schema_v2"):
            validate_task(self.make_task(operation="file_install", parameters=params))

    def test_allowlist_is_finite(self):
        self.assertEqual(
            ALLOWED_OPERATIONS,
            {
                "health_check", "powershell_diagnostics", "ollama_list",
                "ollama_running", "run_project_tests", "compile_project",
                "file_install", "powershell_exec", "desktop_action",
            },
        )



class RelayBranchConfigurationTests(unittest.TestCase):
    def test_refresh_uses_separate_configured_queue_branches(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch("eva_local_bridge.git") as fake_git:
                relay.refresh()
            calls = [call.args[1:] for call in fake_git.call_args_list]
            self.assertTrue(any(any("refs/heads/requests-v2:refs/remotes/origin/requests-v2" in str(arg) for arg in args) for args in calls))
            self.assertTrue(any(any("refs/heads/results-v2:refs/remotes/origin/results-v2" in str(arg) for arg in args) for args in calls))
            self.assertTrue(any(args[-1] == "results-v2" for args in calls))

    def test_rejects_unsafe_relay_branch_names(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(BridgeError, "invalid_relay_branch"):
                Relay(Path(temp), "origin", "../requests", "results")


class LocalBridgeResponseImportTests(unittest.TestCase):
    def make_receipt(self, event_id):
        import hashlib
        import uuid
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        response = "EVA received a correlated GPT response."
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

    def test_imports_only_correlated_hash_verified_response(self):
        import json
        from unittest.mock import patch
        event_id = "a" * 32
        receipt = self.make_receipt(event_id)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin")
            listing = f"events/{event_id}.json\nactivations/{event_id}.json"
            def fake_git(repo, *args, timeout=90):
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return listing
                if args[:1] == ("show",):
                    if args[1] == f"origin/results:activations/{event_id}.json":
                        return json.dumps(receipt)
                    if args[1] == f"origin/results:events/{event_id}.json":
                        return json.dumps({"event_id": event_id})
                raise AssertionError(args)
            with patch("eva_local_bridge.git", side_effect=fake_git):
                imported = relay.import_gpt_responses(root / "inbox")
            self.assertEqual(imported, 1)
            stored = json.loads((root / "inbox" / f"{event_id}.json").read_text(encoding="utf-8"))
            self.assertEqual(stored, receipt)


    def test_rejects_missing_or_malformed_thread_id(self):
        import json
        from unittest.mock import patch
        event_id = "f" * 32
        for thread_id in (None, "invalid thread id"):
            receipt = self.make_receipt(event_id)
            if thread_id is None:
                receipt.pop("thread_id")
            else:
                receipt["thread_id"] = thread_id
            with self.subTest(thread_id=thread_id), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                (root / ".git").mkdir()
                relay = Relay(root, "origin")
                listing = f"events/{event_id}.json\nactivations/{event_id}.json"
                show_calls = []
                def fake_git(repo, *args, timeout=90):
                    if args[:3] == ("ls-tree", "-r", "--name-only"):
                        return listing
                    if args[:1] == ("show",):
                        show_calls.append(args[1])
                        if args[1] == f"origin/results:activations/{event_id}.json":
                            return json.dumps(receipt)
                        if args[1] == f"origin/results:events/{event_id}.json":
                            return json.dumps({"event_id": event_id})
                    raise AssertionError(args)
                with patch("eva_local_bridge.git", side_effect=fake_git):
                    self.assertEqual(relay.import_gpt_responses(root / "inbox"), 0)
                self.assertEqual(show_calls, [f"origin/results:activations/{event_id}.json"])
                self.assertFalse((root / "inbox" / f"{event_id}.json").exists())

    def test_valid_failed_and_submitted_attempt_receipts_are_not_imported(self):
        import uuid
        event_ids = ["c" * 32, "d" * 32]
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        receipts = {
            event_ids[0]: {
                "schema_version": 1, "event_id": event_ids[0],
                "correlation_id": str(uuid.uuid4()), "status": "failed",
                "recorded_at": now,
            },
            event_ids[1]: {
                "schema_version": 1, "event_id": event_ids[1],
                "correlation_id": str(uuid.uuid4()), "status": "submitted_attempted",
                "recorded_at": now,
            },
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", result_branch="results-v2")
            listing = "\n".join(
                [*(f"events/{event_id}.json" for event_id in event_ids),
                 *(f"activations/{event_id}.json" for event_id in event_ids)]
            )
            def fake_git(repo, *args, timeout=90):
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return listing
                if args[:1] == ("show",):
                    return json.dumps(receipts[Path(args[1]).stem])
                raise AssertionError(args)
            with patch("eva_local_bridge.git", side_effect=fake_git):
                imported = relay.import_gpt_responses(root / "inbox")
            self.assertEqual(imported, 0)
            self.assertFalse((root / "inbox").exists())

    def test_unknown_receipt_status_is_rejected_once_per_bridge_run(self):
        import uuid
        event_id = "e" * 32
        receipt = {
            "schema_version": 1, "event_id": event_id,
            "correlation_id": str(uuid.uuid4()), "status": "unknown_status",
            "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", result_branch="results-v2")
            listing = f"events/{event_id}.json\nactivations/{event_id}.json"
            def fake_git(repo, *args, timeout=90):
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return listing
                if args[:1] == ("show",):
                    return json.dumps(receipt)
                raise AssertionError(args)
            with patch("eva_local_bridge.git", side_effect=fake_git):
                with self.assertLogs("eva_local_bridge", level="WARNING") as first:
                    self.assertEqual(relay.import_gpt_responses(root / "inbox"), 0)
                self.assertEqual(len(first.records), 1)
                with patch("eva_local_bridge.logging.getLogger") as logger:
                    self.assertEqual(relay.import_gpt_responses(root / "inbox"), 0)
                    logger.warning.assert_not_called()

    def test_rejects_response_with_wrong_hash(self):
        import json
        from unittest.mock import patch
        event_id = "b" * 32
        receipt = self.make_receipt(event_id)
        receipt["response_sha256"] = "0" * 64
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin")
            listing = f"events/{event_id}.json\nactivations/{event_id}.json"
            def fake_git(repo, *args, timeout=90):
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return listing
                if args[:1] == ("show",):
                    if args[1] == f"origin/results:activations/{event_id}.json":
                        return json.dumps(receipt)
                    if args[1] == f"origin/results:events/{event_id}.json":
                        return json.dumps({"event_id": event_id})
                raise AssertionError(args)
            with patch("eva_local_bridge.git", side_effect=fake_git):
                imported = relay.import_gpt_responses(root / "inbox")
            self.assertEqual(imported, 0)
            self.assertFalse((root / "inbox" / f"{event_id}.json").exists())


class LocalBridgeOperationTests(unittest.TestCase):
    def make_response_receipt(self, event_id="d" * 32):
        response_text = "Verified synthetic GPT response."
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        return {
            "schema_version": 1,
            "event_id": event_id,
            "correlation_id": "00000000-0000-4000-8000-000000000001",
            "status": "response_received",
            "recorded_at": now,
            "response_received_at": now,
            "response_sha256": hashlib.sha256(response_text.encode("utf-8")).hexdigest(),
            "response_text": response_text,
            "thread_id": "0123456789abcdef0123456789abcdef",
        }

    def fake_response_git(self, event_id, receipt):
        listing = f"events/{event_id}.json\nactivations/{event_id}.json"
        def fake_git(repo, *args, timeout=90):
            if args[:3] == ("ls-tree", "-r", "--name-only"):
                return listing
            if args[:1] == ("show",):
                return json.dumps(receipt)
            raise AssertionError(args)
        return fake_git

    def test_import_gpt_responses_preserves_valid_response_round_trip(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "d" * 32
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch("eva_local_bridge.git", side_effect=self.fake_response_git(event_id, receipt)):
                imported = relay.import_gpt_responses(inbox)
            self.assertEqual(imported, 1)
            target = inbox / f"{event_id}.json"
            self.assertTrue(target.is_file())
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), receipt)


    @unittest.skipUnless(os.name == "nt", "Windows handle-bound inbox directory race")
    def test_import_gpt_responses_does_not_ack_after_inbox_path_replacement(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            inbox.mkdir()
            displaced = root / "displaced-inbox"
            event_id = "9" * 32
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_identity = ResponseTempFile._windows_handle_identity
            identity_calls = 0

            def replace_directory_path_after_handle_open(handle):
                nonlocal identity_calls
                identity = original_identity(handle)
                identity_calls += 1
                if identity_calls == 1:
                    inbox.rename(displaced)
                    inbox.mkdir()
                return identity

            with patch.object(
                ResponseTempFile,
                "_windows_handle_identity",
                new=staticmethod(replace_directory_path_after_handle_open),
            ):
                with patch(
                    "eva_local_bridge.git",
                    side_effect=self.fake_response_git(event_id, receipt),
                ):
                    imported = relay.import_gpt_responses(inbox)

            self.assertEqual(identity_calls, 2)
            self.assertEqual(imported, 0)
            published = displaced / f"{event_id}.json"
            self.assertEqual(json.loads(published.read_text(encoding="utf-8")), receipt)
            self.assertEqual(list(inbox.iterdir()), [])
            self.assertFalse((inbox / "processed").exists())
            self.assertFalse((displaced / "processed").exists())
            self.assertFalse(any(
                item.name.startswith(".gpt-response-") for item in root.iterdir()
            ))

    def test_import_gpt_responses_does_not_ack_after_published_target_replacement(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            inbox.mkdir()
            event_id = "8" * 32
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            target = inbox / f"{event_id}.json"
            original_stat = os.stat
            target_identity_checks = 0
            replacement = b'{"writer":"replacement"}\\n'

            def replace_target_before_final_identity_check(path, *args, **kwargs):
                nonlocal target_identity_checks
                if (
                    os.fspath(path) == os.fspath(target)
                    and kwargs.get("follow_symlinks") is False
                ):
                    try:
                        observed = original_stat(path, *args, **kwargs)
                    except FileNotFoundError:
                        raise
                    target_identity_checks += 1
                    if target_identity_checks == 2:
                        target.unlink()
                        target.write_bytes(replacement)
                        return original_stat(path, *args, **kwargs)
                    return observed
                return original_stat(path, *args, **kwargs)

            with patch("eva_local_bridge.os.stat", side_effect=replace_target_before_final_identity_check):
                with patch(
                    "eva_local_bridge.git",
                    side_effect=self.fake_response_git(event_id, receipt),
                ):
                    imported = relay.import_gpt_responses(inbox)

            self.assertEqual(target_identity_checks, 2)
            self.assertEqual(imported, 0)
            self.assertEqual(target.read_bytes(), replacement)
            self.assertFalse((inbox / "processed").exists())
            self.assertFalse(any(
                item.name.startswith(".gpt-response-") for item in root.iterdir()
            ))

    def test_import_gpt_responses_rejects_symlinked_inbox_before_receipt_read(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outside = root / "outside"
            outside.mkdir()
            inbox = root / "inbox"
            try:
                inbox.symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks are unavailable: {exc}")
            event_id = "e" * 32
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch("eva_local_bridge.git", side_effect=self.fake_response_git(event_id, receipt)) as fake_git:
                self.assertEqual(relay.import_gpt_responses(inbox), 0)
                self.assertEqual(fake_git.call_count, 1)
            self.assertEqual(list(outside.iterdir()), [])

    def test_import_gpt_responses_rejects_junctioned_inbox_before_receipt_read(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "f" * 32
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch.object(Path, "is_junction", create=True, return_value=True):
                with patch("eva_local_bridge.git", side_effect=self.fake_response_git(event_id, receipt)) as fake_git:
                    self.assertEqual(relay.import_gpt_responses(inbox), 0)
                    self.assertEqual(fake_git.call_count, 1)
            self.assertFalse(inbox.exists())

    def test_import_gpt_responses_rejects_symlinked_processed_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            inbox.mkdir()
            outside = root / "outside"
            outside.mkdir()
            try:
                (inbox / "processed").symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks are unavailable: {exc}")
            event_id = "1" * 32
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch("eva_local_bridge.git", side_effect=self.fake_response_git(event_id, receipt)) as fake_git:
                self.assertEqual(relay.import_gpt_responses(inbox), 0)
                self.assertEqual(fake_git.call_count, 1)
            self.assertEqual(list(outside.iterdir()), [])

    def test_import_gpt_responses_rejects_symlinked_target_before_receipt_read(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            inbox.mkdir()
            outside = root / "outside.json"
            outside.write_text("unchanged", encoding="utf-8")
            event_id = "2" * 32
            target = inbox / f"{event_id}.json"
            try:
                target.symlink_to(outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"file symlinks are unavailable: {exc}")
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch("eva_local_bridge.git", side_effect=self.fake_response_git(event_id, receipt)) as fake_git:
                self.assertEqual(relay.import_gpt_responses(inbox), 0)
                self.assertEqual(fake_git.call_count, 1)
            self.assertTrue(target.is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "unchanged")

    def test_import_gpt_responses_rejects_symlinked_processed_target(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            processed = inbox / "processed"
            processed.mkdir(parents=True)
            outside = root / "outside.json"
            outside.write_text("unchanged", encoding="utf-8")
            event_id = "3" * 32
            processed_target = processed / f"{event_id}.json"
            try:
                processed_target.symlink_to(outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"file symlinks are unavailable: {exc}")
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch("eva_local_bridge.git", side_effect=self.fake_response_git(event_id, receipt)) as fake_git:
                self.assertEqual(relay.import_gpt_responses(inbox), 0)
                self.assertEqual(fake_git.call_count, 1)
            self.assertTrue(processed_target.is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "unchanged")

    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_cleans_temp_when_final_target_symlink_probe_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "c" * 32
            target = inbox / f"{event_id}.json"
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_is_symlink = Path.is_symlink
            original_create = ResponseTempFile.create
            target_probes = []
            temporary_paths = []

            def inaccessible(candidate):
                if candidate == target:
                    target_probes.append(candidate)
                    if len(target_probes) == 3:
                        raise PermissionError("final inbox target symlink metadata unavailable")
                return original_is_symlink(candidate)

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            with patch(
                "eva_local_bridge.git",
                side_effect=self.fake_response_git(event_id, receipt),
            ) as fake_git:
                with patch.object(Path, "is_symlink", new=inaccessible):
                    with patch(
                        "eva_local_bridge.ResponseTempFile.create",
                        side_effect=tracked_create,
                    ):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(target_probes), 3)
            self.assertEqual(fake_git.call_count, 2)
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertFalse(target.exists())
            self.assertEqual(list(inbox.iterdir()), [])

    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_cleans_temp_when_fsync_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "b" * 32
            target = inbox / f"{event_id}.json"
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_create = ResponseTempFile.create
            temporary_paths = []

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            with patch(
                "eva_local_bridge.git",
                side_effect=self.fake_response_git(event_id, receipt),
            ) as fake_git:
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch(
                        "eva_local_bridge.os.fsync",
                        side_effect=OSError("simulated response temp fsync failure"),
                    ) as fsync:
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(fake_git.call_count, 2)
            self.assertEqual(fsync.call_count, 1)
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertFalse(target.exists())
            self.assertEqual(list(inbox.iterdir()), [])

    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_closes_temp_descriptor_when_fdopen_fails(self):
        import os

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "a" * 32
            target = inbox / f"{event_id}.json"
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_create = ResponseTempFile.create
            descriptors = []
            temporary_paths = []

            def tracked_create(parent):
                temporary_file = original_create(parent)
                descriptors.append(temporary_file.fd)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            with patch(
                "eva_local_bridge.git",
                side_effect=self.fake_response_git(event_id, receipt),
            ) as fake_git:
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch(
                        "eva_local_bridge.os.fdopen",
                        side_effect=OSError("simulated fdopen failure"),
                    ) as fdopen:
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(fake_git.call_count, 2)
            self.assertEqual(fdopen.call_count, 1)
            self.assertEqual(len(descriptors), 1)
            try:
                os.fstat(descriptors[0])
                descriptor_open = True
            except OSError:
                descriptor_open = False
            temporary_exists = temporary_paths[0].exists()
            if descriptor_open:
                os.close(descriptors[0])
            if temporary_exists:
                temporary_paths[0].unlink()
            self.assertFalse(descriptor_open)
            self.assertFalse(temporary_exists)
            self.assertFalse(target.exists())

    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_cleans_temp_when_atomic_replace_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "d" * 32
            target = inbox / f"{event_id}.json"
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_create = ResponseTempFile.create
            temporary_paths = []
            publish_calls = []

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            def fail_publish(temporary_file, destination, expected_directory_identity=None):
                publish_calls.append(True)
                raise OSError("simulated atomic inbox publish failure")

            with patch(
                "eva_local_bridge.git",
                side_effect=self.fake_response_git(event_id, receipt),
            ) as fake_git:
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch.object(ResponseTempFile, "publish", new=fail_publish):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(fake_git.call_count, 2)
            self.assertEqual(len(publish_calls), 1)
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertFalse(target.exists())
            self.assertEqual(list(inbox.iterdir()), [])

    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_cleans_temp_when_temp_write_fails(self):
        import os

        class WriteFailingHandle:
            def __init__(self, wrapped):
                self.wrapped = wrapped

            def __enter__(self):
                self.wrapped.__enter__()
                return self

            def write(self, value):
                raise OSError("simulated response temp write failure")

            def flush(self):
                return self.wrapped.flush()

            def fileno(self):
                return self.wrapped.fileno()

            def __exit__(self, exc_type, exc_value, traceback):
                return self.wrapped.__exit__(exc_type, exc_value, traceback)

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "f" * 32
            target = inbox / f"{event_id}.json"
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_create = ResponseTempFile.create
            original_fdopen = os.fdopen
            temporary_paths = []

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            def write_failing_fdopen(descriptor, *args, **kwargs):
                return WriteFailingHandle(original_fdopen(descriptor, *args, **kwargs))

            with patch(
                "eva_local_bridge.git",
                side_effect=self.fake_response_git(event_id, receipt),
            ) as fake_git:
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch(
                        "eva_local_bridge.os.fdopen",
                        side_effect=write_failing_fdopen,
                    ):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(fake_git.call_count, 2)
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertFalse(target.exists())
            self.assertEqual(list(inbox.iterdir()), [])

    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_cleans_temp_when_temp_close_fails(self):
        import os

        class CloseFailingHandle:
            def __init__(self, wrapped):
                self.wrapped = wrapped

            def __enter__(self):
                self.wrapped.__enter__()
                return self

            def write(self, value):
                return self.wrapped.write(value)

            def flush(self):
                return self.wrapped.flush()

            def fileno(self):
                return self.wrapped.fileno()

            def __exit__(self, exc_type, exc_value, traceback):
                self.wrapped.__exit__(exc_type, exc_value, traceback)
                raise OSError("simulated response temp close failure")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "e" * 32
            target = inbox / f"{event_id}.json"
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_create = ResponseTempFile.create
            original_fdopen = os.fdopen
            temporary_paths = []

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            def close_failing_fdopen(descriptor, *args, **kwargs):
                return CloseFailingHandle(original_fdopen(descriptor, *args, **kwargs))

            with patch(
                "eva_local_bridge.git",
                side_effect=self.fake_response_git(event_id, receipt),
            ) as fake_git:
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch(
                        "eva_local_bridge.os.fdopen",
                        side_effect=close_failing_fdopen,
                    ):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(fake_git.call_count, 2)
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertFalse(target.exists())
            self.assertEqual(list(inbox.iterdir()), [])

    def make_handoff_event(self):
        now = dt.datetime.now(dt.timezone.utc)
        task_id = "cycle57-task"
        event_id = hashlib.sha256(
            ("eva.task.completed:" + task_id).encode("utf-8")
        ).hexdigest()[:32]
        return {
            "schema_version": 1,
            "event_id": event_id,
            "event_type": "eva.task.completed",
            "created_at": now.isoformat(),
            "expires_at": (now + dt.timedelta(hours=1)).isoformat(),
            "task": {
                "task_id": task_id,
                "objective": "Verify handoff publisher path safety",
                "summary": "Synthetic regression event for Project 4.",
                "status": "completed",
                "completed_steps": 1,
            },
            "source": {"project": "Project 4", "component": "autonomous_loop"},
        }

    def test_flush_handoff_outbox_rejects_linked_ancestor_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            real_parent = root / "real-parent"
            (real_parent / "outbox").mkdir(parents=True)
            alias = root / "alias"
            try:
                alias.symlink_to(real_parent, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks are unavailable: {exc}")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch.object(relay, "publish_handoff_event") as publish:
                with self.assertRaisesRegex(BridgeError, "unsafe_handoff_outbox"):
                    relay.flush_handoff_outbox(alias / "outbox")
                publish.assert_not_called()

    def test_flush_handoff_outbox_fails_closed_when_junction_probe_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outbox = root / "outbox"
            outbox.mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")

            def inaccessible(candidate):
                if candidate == root:
                    raise PermissionError("junction metadata unavailable")
                return False

            with patch.object(
                Path, "is_junction", create=True, new=inaccessible,
            ):
                with patch.object(relay, "publish_handoff_event") as publish:
                    with self.assertRaisesRegex(BridgeError, "unsafe_handoff_outbox"):
                        relay.flush_handoff_outbox(outbox)
                    publish.assert_not_called()
            self.assertTrue(outbox.is_dir())

    def test_flush_handoff_outbox_fails_closed_when_symlink_probe_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outbox = root / "outbox"
            outbox.mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_is_symlink = Path.is_symlink

            def inaccessible(candidate):
                if candidate == root:
                    raise PermissionError("symlink metadata unavailable")
                return original_is_symlink(candidate)

            with patch.object(Path, "is_symlink", new=inaccessible):
                with patch.object(relay, "publish_handoff_event") as publish:
                    with self.assertRaisesRegex(BridgeError, "unsafe_handoff_outbox"):
                        relay.flush_handoff_outbox(outbox)
                    publish.assert_not_called()
            self.assertTrue(outbox.is_dir())

    def test_import_gpt_responses_fails_closed_when_symlink_probe_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            event_id = "6" * 32
            calls = []

            def fake_git(repo, *args, timeout=90):
                calls.append(args)
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return f"events/{event_id}.json\nactivations/{event_id}.json"
                raise AssertionError(args)

            relay = Relay(root, "origin", "requests-v2", "results-v2")
            inbox = root / "inbox"
            original_is_symlink = Path.is_symlink

            def inaccessible(candidate):
                if candidate == root:
                    raise PermissionError("symlink metadata unavailable")
                return original_is_symlink(candidate)

            with patch("eva_local_bridge.git", side_effect=fake_git):
                with patch.object(Path, "is_symlink", new=inaccessible):
                    self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][:3], ("ls-tree", "-r", "--name-only"))
            self.assertFalse(inbox.exists())

    def test_import_gpt_responses_fails_closed_when_junction_probe_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            event_id = "7" * 32
            calls = []

            def fake_git(repo, *args, timeout=90):
                calls.append(args)
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return f"events/{event_id}.json\nactivations/{event_id}.json"
                raise AssertionError(args)

            relay = Relay(root, "origin", "requests-v2", "results-v2")
            inbox = root / "inbox"

            def inaccessible(candidate):
                if candidate == root:
                    raise PermissionError("junction metadata unavailable")
                return False

            with patch("eva_local_bridge.git", side_effect=fake_git):
                with patch.object(
                    Path, "is_junction", create=True, new=inaccessible,
                ):
                    self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][:3], ("ls-tree", "-r", "--name-only"))
            self.assertFalse(inbox.exists())

    def test_flush_handoff_outbox_rejects_junctioned_ancestor_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            alias = root / "junction-parent"
            alias.mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch.object(
                Path, "is_junction", create=True,
                new=lambda candidate: candidate == alias,
            ):
                with patch.object(relay, "publish_handoff_event") as publish:
                    with self.assertRaisesRegex(BridgeError, "unsafe_handoff_outbox"):
                        relay.flush_handoff_outbox(alias / "outbox")
                    publish.assert_not_called()

    def test_import_gpt_responses_fails_closed_when_processed_target_junction_probe_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            processed = inbox / "processed"
            processed.mkdir(parents=True)
            event_id = "8" * 32
            processed_target = processed / f"{event_id}.json"
            processed_target.write_text("preserve-me", encoding="utf-8")
            calls = []
            junction_probes = []

            def fake_git(repo, *args, timeout=90):
                calls.append(args)
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return f"events/{event_id}.json\nactivations/{event_id}.json"
                raise AssertionError(args)

            relay = Relay(root, "origin", "requests-v2", "results-v2")

            def inaccessible(candidate):
                if candidate == processed_target:
                    junction_probes.append(candidate)
                    raise PermissionError("processed target junction metadata unavailable")
                return False

            with patch("eva_local_bridge.git", side_effect=fake_git):
                with patch.object(
                    Path, "is_junction", create=True, new=inaccessible,
                ):
                    self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(junction_probes, [processed_target])
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][:3], ("ls-tree", "-r", "--name-only"))
            self.assertEqual(processed_target.read_text(encoding="utf-8"), "preserve-me")
            self.assertFalse((inbox / f"{event_id}.json").exists())

    def test_import_gpt_responses_fails_closed_when_processed_target_symlink_probe_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            processed = inbox / "processed"
            processed.mkdir(parents=True)
            event_id = "9" * 32
            processed_target = processed / f"{event_id}.json"
            processed_target.write_text("preserve-me", encoding="utf-8")
            calls = []

            def fake_git(repo, *args, timeout=90):
                calls.append(args)
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return f"events/{event_id}.json\nactivations/{event_id}.json"
                raise AssertionError(args)

            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_is_symlink = Path.is_symlink

            def inaccessible(candidate):
                if candidate == processed_target:
                    raise PermissionError("processed target symlink metadata unavailable")
                return original_is_symlink(candidate)

            with patch("eva_local_bridge.git", side_effect=fake_git):
                with patch.object(Path, "is_symlink", new=inaccessible):
                    self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][:3], ("ls-tree", "-r", "--name-only"))
            self.assertEqual(processed_target.read_text(encoding="utf-8"), "preserve-me")
            self.assertFalse((inbox / f"{event_id}.json").exists())

    def test_import_gpt_responses_fails_closed_when_processed_target_exists_probe_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            processed = inbox / "processed"
            processed.mkdir(parents=True)
            event_id = "a" * 32
            processed_target = processed / f"{event_id}.json"
            processed_target.write_text("preserve-me", encoding="utf-8")
            calls = []

            def fake_git(repo, *args, timeout=90):
                calls.append(args)
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return f"events/{event_id}.json\nactivations/{event_id}.json"
                raise AssertionError(args)

            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_exists = Path.exists

            def inaccessible(candidate):
                if candidate == processed_target:
                    raise PermissionError("processed target existence metadata unavailable")
                return original_exists(candidate)

            with patch("eva_local_bridge.git", side_effect=fake_git):
                with patch.object(Path, "exists", new=inaccessible):
                    self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][:3], ("ls-tree", "-r", "--name-only"))
            self.assertEqual(processed_target.read_text(encoding="utf-8"), "preserve-me")
            self.assertFalse((inbox / f"{event_id}.json").exists())

    def test_import_gpt_responses_rejects_junctioned_ancestor_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            alias = root / "junction-parent"
            alias.mkdir()
            event_id = "5" * 32
            calls = []
            junction_probes = []

            def fake_git(repo, *args, timeout=90):
                calls.append(args)
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return f"events/{event_id}.json\nactivations/{event_id}.json"
                raise AssertionError(args)

            relay = Relay(root, "origin", "requests-v2", "results-v2")
            def junction_probe(candidate):
                junction_probes.append(candidate)
                return candidate == alias

            with patch("eva_local_bridge.git", side_effect=fake_git):
                with patch.object(
                    Path, "is_junction", create=True,
                    new=junction_probe,
                ):
                    self.assertEqual(relay.import_gpt_responses(alias / "inbox"), 0)
            self.assertIn(alias, junction_probes)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][:3], ("ls-tree", "-r", "--name-only"))
            self.assertFalse((alias / "inbox" / f"{event_id}.json").exists())

    def test_import_gpt_responses_rejects_linked_ancestor_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            real_parent = root / "real-parent"
            (real_parent / "inbox").mkdir(parents=True)
            alias = root / "alias"
            try:
                alias.symlink_to(real_parent, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks are unavailable: {exc}")
            event_id = "4" * 32
            calls = []
            def fake_git(repo, *args, timeout=90):
                calls.append(args)
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return f"events/{event_id}.json\nactivations/{event_id}.json"
                raise AssertionError(args)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_is_symlink = Path.is_symlink
            symlink_probes = []

            def track_symlink(candidate):
                if candidate == alias:
                    symlink_probes.append(candidate)
                return original_is_symlink(candidate)

            with patch("eva_local_bridge.git", side_effect=fake_git):
                with patch.object(Path, "is_symlink", new=track_symlink):
                    self.assertEqual(relay.import_gpt_responses(alias / "inbox"), 0)
            self.assertEqual(symlink_probes, [alias])
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][:3], ("ls-tree", "-r", "--name-only"))
            self.assertFalse((real_parent / "inbox" / f"{event_id}.json").exists())

    def test_flush_handoff_outbox_publishes_and_removes_valid_event(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outbox = root / "outbox"
            outbox.mkdir()
            event = self.make_handoff_event()
            source = outbox / f"{event['event_id']}.json"
            source.write_text(json.dumps(event), encoding="utf-8")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch.object(relay, "publish_handoff_event") as publish:
                self.assertEqual(relay.flush_handoff_outbox(outbox), 1)
                publish.assert_called_once_with(event)
            self.assertFalse(source.exists())

    def test_flush_handoff_outbox_rejects_symlinked_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outside = root / "outside"
            outside.mkdir()
            event = self.make_handoff_event()
            source = outside / f"{event['event_id']}.json"
            source.write_text(json.dumps(event), encoding="utf-8")
            outbox = root / "outbox"
            try:
                outbox.symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks are unavailable: {exc}")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch.object(relay, "publish_handoff_event") as publish:
                with self.assertRaisesRegex(BridgeError, "unsafe_handoff_outbox"):
                    relay.flush_handoff_outbox(outbox)
                publish.assert_not_called()
            self.assertTrue(source.is_file())

    def test_flush_handoff_outbox_rejects_junctioned_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outbox = root / "outbox"
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch.object(Path, "is_junction", create=True, return_value=True):
                with patch.object(relay, "publish_handoff_event") as publish:
                    with self.assertRaisesRegex(BridgeError, "unsafe_handoff_outbox"):
                        relay.flush_handoff_outbox(outbox)
                    publish.assert_not_called()
            self.assertFalse(outbox.exists())

    def test_flush_handoff_outbox_rejects_symlinked_event_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outbox = root / "outbox"
            outbox.mkdir()
            event = self.make_handoff_event()
            outside = root / "outside.json"
            outside.write_text(json.dumps(event), encoding="utf-8")
            source = outbox / f"{event['event_id']}.json"
            try:
                source.symlink_to(outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"file symlinks are unavailable: {exc}")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch.object(relay, "publish_handoff_event") as publish:
                self.assertEqual(relay.flush_handoff_outbox(outbox), 0)
                publish.assert_not_called()
            self.assertTrue(source.is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), json.dumps(event))

    def test_flush_handoff_outbox_keeps_file_changed_during_publish(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outbox = root / "outbox"
            outbox.mkdir()
            event = self.make_handoff_event()
            source = outbox / f"{event['event_id']}.json"
            source.write_text(json.dumps(event), encoding="utf-8")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            def mutate_source(_event):
                source.write_text('{"changed":true}', encoding="utf-8")
            with patch.object(relay, "publish_handoff_event", side_effect=mutate_source):
                self.assertEqual(relay.flush_handoff_outbox(outbox), 0)
            self.assertTrue(source.is_file())
            self.assertEqual(source.read_text(encoding="utf-8"), '{"changed":true}')

    def test_publish_handoff_event_rejects_invalid_event_before_git_or_filesystem(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            event = self.make_handoff_event()
            event["event_id"] = "../escape"
            with patch("eva_local_bridge._run") as fake_run, patch("eva_local_bridge.git") as fake_git:
                with self.assertRaisesRegex(BridgeError, "invalid_handoff_event_id"):
                    relay.publish_handoff_event(event)
                fake_run.assert_not_called()
                fake_git.assert_not_called()
            self.assertFalse((root / "events").exists())
            self.assertFalse((root / "escape.json").exists())

    def test_publish_handoff_event_rejects_symlinked_events_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outside = root / "outside"
            outside.mkdir()
            try:
                (root / "events").symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks are unavailable: {exc}")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            event = self.make_handoff_event()
            completed = subprocess.CompletedProcess([], 1, "", "")
            with patch("eva_local_bridge._run", return_value=completed), patch("eva_local_bridge.git") as fake_git:
                with self.assertRaisesRegex(BridgeError, "unsafe_events_directory"):
                    relay.publish_handoff_event(event)
                fake_git.assert_not_called()
            self.assertEqual(list(outside.iterdir()), [])

    def test_publish_handoff_event_rejects_symlinked_target(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            events = root / "events"
            events.mkdir()
            event = self.make_handoff_event()
            outside = root / "outside.json"
            outside.write_text("unchanged", encoding="utf-8")
            target = events / f"{event['event_id']}.json"
            try:
                target.symlink_to(outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"file symlinks are unavailable: {exc}")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            completed = subprocess.CompletedProcess([], 1, "", "")
            with patch("eva_local_bridge._run", return_value=completed), patch("eva_local_bridge.git") as fake_git:
                with self.assertRaisesRegex(BridgeError, "unsafe_handoff_target"):
                    relay.publish_handoff_event(event)
                fake_git.assert_not_called()
            self.assertTrue(target.is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "unchanged")

    def test_publish_handoff_event_does_not_follow_preplanted_temp_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            events = root / "events"
            events.mkdir()
            event = self.make_handoff_event()
            outside = root / "outside.txt"
            outside.write_text("unchanged", encoding="utf-8")
            planted = events / f"{event['event_id']}.tmp"
            try:
                planted.symlink_to(outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"file symlinks are unavailable: {exc}")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            def fake_run(args, **kwargs):
                if "cat-file" in args:
                    return subprocess.CompletedProcess(args, 1, "", "")
                if "diff" in args:
                    return subprocess.CompletedProcess(args, 1, "", "")
                return subprocess.CompletedProcess(args, 0, "", "")
            with patch("eva_local_bridge._run", side_effect=fake_run), patch("eva_local_bridge.git"):
                relay.publish_handoff_event(event)
            target = events / f"{event['event_id']}.json"
            self.assertTrue(target.is_file())
            self.assertFalse(target.is_symlink())
            self.assertTrue(planted.is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "unchanged")
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["event_id"], event["event_id"])

    def test_publish_handoff_event_rejects_junctioned_events_directory(self):
        from unittest.mock import patch as mock_patch
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            event = self.make_handoff_event()
            completed = subprocess.CompletedProcess([], 1, "", "")
            with mock_patch.object(Path, "is_junction", create=True, return_value=True):
                with patch("eva_local_bridge._run", return_value=completed), patch("eva_local_bridge.git") as fake_git:
                    with self.assertRaisesRegex(BridgeError, "unsafe_events_directory"):
                        relay.publish_handoff_event(event)
                    fake_git.assert_not_called()
            self.assertFalse((root / "events").exists())

    def test_publish_result_rejects_unsafe_task_id_before_filesystem_write(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            value = {
                "schema_version": 1, "task_id": "../escape",
                "operation": "health_check", "status": "success",
                "completed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "result": {},
            }
            with patch("eva_local_bridge.git") as fake_git:
                with self.assertRaisesRegex(BridgeError, "invalid_task_id"):
                    relay.publish_result("../escape", value)
                fake_git.assert_not_called()
            self.assertFalse((root / "results").exists())
            self.assertFalse((root / "escape.json").exists())

    def test_publish_result_rejects_mismatched_task_id(self):
        task_id = "a" * 32
        value = {
            "schema_version": 1, "task_id": "b" * 32,
            "operation": "health_check", "status": "success",
            "completed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "result": {},
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch("eva_local_bridge.git") as fake_git:
                with self.assertRaisesRegex(BridgeError, "result_task_id_mismatch"):
                    relay.publish_result(task_id, value)
                fake_git.assert_not_called()
            self.assertFalse((root / "results").exists())

    def test_publish_result_rejects_symlinked_results_directory(self):
        task_id = "a" * 32
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            outside = root / "outside"
            outside.mkdir()
            try:
                (root / "results").symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlinks are unavailable: {exc}")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            value = {
                "schema_version": 1, "task_id": task_id,
                "operation": "health_check", "status": "success",
                "completed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "result": {},
            }
            with patch("eva_local_bridge.git") as fake_git:
                with self.assertRaisesRegex(BridgeError, "unsafe_results_directory"):
                    relay.publish_result(task_id, value)
                fake_git.assert_not_called()
            self.assertEqual(list(outside.iterdir()), [])

    def test_publish_result_rejects_junction_results_directory(self):
        from unittest.mock import patch as mock_patch
        task_id = "c" * 32
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            value = {
                "schema_version": 1, "task_id": task_id,
                "operation": "health_check", "status": "success",
                "completed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "result": {},
            }
            with mock_patch.object(Path, "is_junction", create=True, return_value=True):
                with patch("eva_local_bridge.git") as fake_git:
                    with self.assertRaisesRegex(BridgeError, "unsafe_results_directory"):
                        relay.publish_result(task_id, value)
                    fake_git.assert_not_called()
            self.assertFalse((root / "results").exists())

    def test_publish_result_does_not_follow_preplanted_temp_symlink(self):
        task_id = "b" * 32
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            results = root / "results"
            results.mkdir()
            outside = root / "outside.txt"
            outside.write_text("unchanged", encoding="utf-8")
            planted = results / f"{task_id}.tmp"
            try:
                planted.symlink_to(outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"file symlinks are unavailable: {exc}")
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            value = {
                "schema_version": 1, "task_id": task_id,
                "operation": "health_check", "status": "success",
                "completed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "result": {"passed": True},
            }
            with patch("eva_local_bridge.git"):
                relay.publish_result(task_id, value)
            published = results / f"{task_id}.json"
            self.assertTrue(published.is_file())
            self.assertFalse(published.is_symlink())
            self.assertTrue(planted.is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "unchanged")
            self.assertEqual(json.loads(published.read_text(encoding="utf-8"))["task_id"], task_id)

    def test_publish_result_replaces_oversized_utf8_payload_with_bounded_error(self):
        from eva_local_bridge import MAX_RESULT_BYTES
        task_id = "a" * 32
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            oversized = {
                "schema_version": 1, "task_id": task_id,
                "operation": "health_check", "status": "success",
                "completed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "result": {"text": "€" * 1_000_001},
            }
            with patch("eva_local_bridge.git"):
                relay.publish_result(task_id, oversized)
            path = root / "results" / f"{task_id}.json"
            raw = path.read_bytes()
            self.assertLessEqual(len(raw), MAX_RESULT_BYTES)
            published = json.loads(raw.decode("utf-8"))
            self.assertEqual(published["status"], "error")
            self.assertEqual(published["operation"], "rejected_or_failed")
            self.assertEqual(published["error_code"], "result_too_large")
            self.assertEqual(published["task_id"], task_id)

    def test_health_check_returns_only_non_sensitive_summary(self):
        with tempfile.TemporaryDirectory() as temp:
            result = run_operation("health_check", Path(temp))
        self.assertIn("python_version", result)
        self.assertIn("platform", result)
        self.assertNotIn("username", result)
        self.assertNotIn("environment", result)
        self.assertNotIn("path", result)

    def test_compile_project_compiles_python_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "sample.py").write_text("answer = 42\n", encoding="utf-8")
            (root / ".venv").mkdir()
            (root / ".venv" / "ignored.py").write_text("this is not valid python !!!\n", encoding="utf-8")
            result = run_operation("compile_project", root)
            self.assertFalse((root / "__pycache__").exists())
        self.assertTrue(result["passed"])
        self.assertEqual(result["files_compiled"], 1)

    def test_project_test_runner_returns_aggregate_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "tests").mkdir()
            (root / "tests" / "test_sample.py").write_text(
                "import unittest\nclass T(unittest.TestCase):\n def test_ok(self): self.assertTrue(True)\n",
                encoding="utf-8",
            )
            result = run_operation("run_project_tests", root)
            self.assertFalse((root / "tests" / "__pycache__").exists())
        self.assertTrue(result["passed"])
        self.assertEqual(result["tests_run"], 1)
        self.assertNotIn("stdout", result)
        self.assertNotIn("stderr", result)


    def test_rejects_nonstandard_json_constants(self):
        from eva_local_bridge import _strict_json_object
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant):
                raw = '{"value":' + constant + '}'
                with self.assertRaisesRegex(BridgeError, "invalid_json"):
                    _strict_json_object(raw, "invalid_json")

    def test_brackets_inside_json_strings_do_not_count_as_nesting(self):
        from eva_local_bridge import _strict_json_object
        raw = json.dumps({"value": "[" * 300 + "}" * 300 + "]"})
        self.assertEqual(_strict_json_object(raw, "invalid_json")["value"], "[" * 300 + "}" * 300 + "]")

    def test_accepts_exact_portable_json_nesting_limit(self):
        from eva_local_bridge import _strict_json_object
        raw = '{"nested":' + ('[' * 255) + '0' + (']' * 255) + '}'
        self.assertIn("nested", _strict_json_object(raw, "invalid_json"))




    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_does_not_overwrite_target_created_at_publish(self):
        import os

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "1" * 32
            target = inbox / f"{event_id}.json"
            receipt = LocalBridgeOperationTests.make_response_receipt(self, event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_publish = ResponseTempFile.publish
            original_create = ResponseTempFile.create
            temporary_paths = []
            publish_calls = []
            original_content = '{"preexisting":"keep"}'

            def competing_publish(temporary_file, destination, expected_directory_identity=None):
                publish_calls.append(True)
                Path(destination).write_text(original_content, encoding="utf-8")
                return original_publish(
                    temporary_file, destination,
                    expected_directory_identity=expected_directory_identity,
                )

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            with patch(
                "eva_local_bridge.git",
                side_effect=LocalBridgeOperationTests.fake_response_git(self, event_id, receipt),
            ):
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch.object(ResponseTempFile, "publish", new=competing_publish):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(publish_calls), 1)
            self.assertEqual(target.read_text(encoding="utf-8"), original_content)
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertEqual(list(inbox.iterdir()), [target])


    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_cleans_temp_when_temp_flush_fails(self):
        import os

        class FlushFailingHandle:
            def __init__(self, wrapped):
                self.wrapped = wrapped
                self.write_calls = 0
                self.flush_calls = 0

            def __enter__(self):
                self.wrapped.__enter__()
                return self

            def write(self, value):
                self.write_calls += 1
                return self.wrapped.write(value)

            def flush(self):
                self.flush_calls += 1
                raise OSError("simulated response temp flush failure")

            def fileno(self):
                return self.wrapped.fileno()

            def __exit__(self, exc_type, exc_value, traceback):
                return self.wrapped.__exit__(exc_type, exc_value, traceback)

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "1" * 32
            target = inbox / f"{event_id}.json"
            receipt = self.make_response_receipt(event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_create = ResponseTempFile.create
            original_fdopen = os.fdopen
            temporary_paths = []
            handles = []

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            def flush_failing_fdopen(descriptor, *args, **kwargs):
                handle = FlushFailingHandle(original_fdopen(descriptor, *args, **kwargs))
                handles.append(handle)
                return handle

            with patch(
                "eva_local_bridge.git",
                side_effect=self.fake_response_git(event_id, receipt),
            ) as fake_git:
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch(
                        "eva_local_bridge.os.fdopen",
                        side_effect=flush_failing_fdopen,
                    ):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(fake_git.call_count, 2)
            self.assertEqual(len(handles), 1)
            self.assertGreater(handles[0].write_calls, 0)
            self.assertEqual(handles[0].flush_calls, 1)
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertFalse(target.exists())
            self.assertEqual(list(inbox.iterdir()), [])


class LocalBridgeActiveTargetProbeTests(unittest.TestCase):
    def test_import_gpt_responses_fails_closed_when_inbox_target_exists_probe_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "b" * 32
            target = inbox / f"{event_id}.json"
            calls = []
            exists_probes = []

            def fake_git(repo, *args, timeout=90):
                calls.append(args)
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return f"events/{event_id}.json\nactivations/{event_id}.json"
                raise AssertionError(args)

            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_exists = Path.exists

            def inaccessible(candidate):
                if candidate == target:
                    exists_probes.append(candidate)
                    raise PermissionError("inbox target existence metadata unavailable")
                return original_exists(candidate)

            with patch("eva_local_bridge.git", side_effect=fake_git):
                with patch.object(Path, "exists", new=inaccessible):
                    self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(exists_probes, [target])
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][:3], ("ls-tree", "-r", "--name-only"))
            self.assertFalse(target.exists())
            self.assertFalse(inbox.exists())



    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_does_not_replace_directory_created_at_publish(self):
        import os

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "2" * 32
            target = inbox / f"{event_id}.json"
            receipt = LocalBridgeOperationTests.make_response_receipt(self, event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_publish = ResponseTempFile.publish
            original_create = ResponseTempFile.create
            temporary_paths = []
            publish_calls = []

            def competing_publish(temporary_file, destination, expected_directory_identity=None):
                publish_calls.append(True)
                Path(destination).mkdir()
                return original_publish(
                    temporary_file, destination,
                    expected_directory_identity=expected_directory_identity,
                )

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            with patch(
                "eva_local_bridge.git",
                side_effect=LocalBridgeOperationTests.fake_response_git(self, event_id, receipt),
            ):
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch.object(ResponseTempFile, "publish", new=competing_publish):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(publish_calls), 1)
            self.assertTrue(target.is_dir())
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertEqual(list(inbox.iterdir()), [target])



    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_rejects_symlink_created_at_publish(self):
        import os

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "3" * 32
            target = inbox / f"{event_id}.json"
            outside = root / "outside.json"
            original_content = '{"outside":"must remain unchanged"}'
            outside.write_text(original_content, encoding="utf-8")
            receipt = LocalBridgeOperationTests.make_response_receipt(self, event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_publish = ResponseTempFile.publish
            original_create = ResponseTempFile.create
            temporary_paths = []
            publish_calls = []

            def competing_publish(temporary_file, destination, expected_directory_identity=None):
                publish_calls.append(True)
                Path(destination).symlink_to(outside)
                return original_publish(
                    temporary_file, destination,
                    expected_directory_identity=expected_directory_identity,
                )

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            with patch(
                "eva_local_bridge.git",
                side_effect=LocalBridgeOperationTests.fake_response_git(self, event_id, receipt),
            ):
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch.object(ResponseTempFile, "publish", new=competing_publish):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(publish_calls), 1)
            self.assertTrue(target.is_symlink())
            self.assertTrue(os.path.samefile(target, outside))
            self.assertEqual(outside.read_text(encoding="utf-8"), original_content)
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertEqual(list(inbox.iterdir()), [target])



    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    def test_import_gpt_responses_rejects_replaced_inbox_parent_at_publish(self):
        import os

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            displaced = root / "displaced-inbox"
            event_id = "4" * 32
            target = inbox / f"{event_id}.json"
            receipt = LocalBridgeOperationTests.make_response_receipt(self, event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_publish = ResponseTempFile.publish
            original_create = ResponseTempFile.create
            temporary_paths = []
            publish_calls = []

            def replace_parent_before_publish(temporary_file, destination, expected_directory_identity=None):
                publish_calls.append(True)
                inbox.rename(displaced)
                inbox.mkdir()
                # The helper must compare the opened directory handle with the
                # captured inbox identity and refuse to publish into the replacement.
                return original_publish(
                    temporary_file, destination,
                    expected_directory_identity=expected_directory_identity,
                )

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            with patch(
                "eva_local_bridge.git",
                side_effect=LocalBridgeOperationTests.fake_response_git(self, event_id, receipt),
            ):
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch.object(ResponseTempFile, "publish", new=replace_parent_before_publish):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(publish_calls), 1)
            self.assertFalse(target.exists())
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertEqual(list(inbox.iterdir()), [])
            self.assertEqual(list(displaced.iterdir()), [])


    @unittest.skipIf(sys.platform == "linux", "Linux uses O_TMPFILE; covered by response-temp helper tests")
    @unittest.skipIf(sys.platform == "linux", "Windows named-temp directory-swap regression")
    def test_import_gpt_responses_does_not_unlink_replacement_leaf_after_parent_swap(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            displaced = root / "displaced-inbox"
            event_id = "5" * 32
            target = inbox / f"{event_id}.json"
            replacement_content = '{"writer":"concurrent replacement"}'
            receipt = LocalBridgeOperationTests.make_response_receipt(self, event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_publish = ResponseTempFile.publish
            original_create = ResponseTempFile.create
            temporary_paths = []
            publish_calls = []

            def replace_parent_and_leaf(temporary_file, destination, expected_directory_identity=None):
                publish_calls.append(True)
                inbox.rename(displaced)
                inbox.mkdir()
                target.write_text(replacement_content, encoding="utf-8")
                return original_publish(
                    temporary_file, destination,
                    expected_directory_identity=expected_directory_identity,
                )

            def tracked_create(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            with patch(
                "eva_local_bridge.git",
                side_effect=LocalBridgeOperationTests.fake_response_git(self, event_id, receipt),
            ):
                with patch(
                    "eva_local_bridge.ResponseTempFile.create",
                    side_effect=tracked_create,
                ):
                    with patch.object(ResponseTempFile, "publish", new=replace_parent_and_leaf):
                        self.assertEqual(relay.import_gpt_responses(inbox), 0)

            self.assertEqual(len(publish_calls), 1)
            self.assertTrue(target.is_file())
            self.assertEqual(target.read_text(encoding="utf-8"), replacement_content)
            self.assertEqual(len(temporary_paths), 1)
            self.assertFalse(temporary_paths[0].exists())
            self.assertEqual(list(displaced.iterdir()), [])


    def test_import_gpt_responses_does_not_count_replaced_leaf_after_publish(self):
        import os

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "6" * 32
            target = inbox / f"{event_id}.json"
            replacement_content = '{"writer":"concurrent leaf replacement"}'
            receipt = LocalBridgeOperationTests.make_response_receipt(self, event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_stat = os.stat
            original_unlink = Path.unlink
            replaced = []

            def replace_leaf_after_identity_check(path, *args, **kwargs):
                result = original_stat(path, *args, **kwargs)
                if Path(path) == target and not replaced:
                    original_unlink(target)
                    target.write_text(replacement_content, encoding="utf-8")
                    replaced.append(True)
                return result

            with patch(
                "eva_local_bridge.git",
                side_effect=LocalBridgeOperationTests.fake_response_git(self, event_id, receipt),
            ):
                with patch(
                    "eva_local_bridge.os.stat",
                    side_effect=replace_leaf_after_identity_check,
                ):
                    imported = relay.import_gpt_responses(inbox)

            self.assertEqual(replaced, [True])
            self.assertEqual(imported, 0)
            self.assertEqual(target.read_text(encoding="utf-8"), replacement_content)


    @unittest.skipIf(sys.platform == "linux", "Windows named-temp cleanup race regression")
    def test_import_gpt_responses_does_not_unlink_replaced_temp_leaf_during_cleanup(self):
        import os

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "7" * 32
            target = inbox / f"{event_id}.json"
            replacement_content = '{"writer":"concurrent temp replacement"}'
            receipt = LocalBridgeOperationTests.make_response_receipt(self, event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_create = ResponseTempFile.create
            original_stat = os.stat
            original_unlink = Path.unlink
            temporary_paths = []
            replaced = []
            target_stat_calls = []

            def capture_temporary(parent):
                temporary_file = original_create(parent)
                if temporary_file.path is not None:
                    temporary_paths.append(temporary_file.path)
                return temporary_file

            def replace_temp_after_final_target_check(path, *args, **kwargs):
                result = original_stat(path, *args, **kwargs)
                if Path(path) == target:
                    target_stat_calls.append(True)
                if Path(path) == target and len(target_stat_calls) == 2 and len(temporary_paths) == 1 and not replaced:
                    original_unlink(temporary_paths[0])
                    temporary_paths[0].write_text(replacement_content, encoding="utf-8")
                    replaced.append(True)
                return result

            with patch(
                "eva_local_bridge.git",
                side_effect=LocalBridgeOperationTests.fake_response_git(self, event_id, receipt),
            ):
                with patch("eva_local_bridge.ResponseTempFile.create", side_effect=capture_temporary):
                    with patch("eva_local_bridge.os.stat", side_effect=replace_temp_after_final_target_check):
                        imported = relay.import_gpt_responses(inbox)

            self.assertEqual(imported, 1)
            self.assertEqual(replaced, [True])
            self.assertEqual(len(temporary_paths), 1)
            self.assertEqual(temporary_paths[0].read_text(encoding="utf-8"), replacement_content)


    @unittest.skipIf(sys.platform == "linux", "Windows named-temp handle cleanup regression")
    def test_import_gpt_responses_preserves_temp_replacement_between_identity_check_and_unlink(self):
        import os

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            event_id = "8" * 32
            target = inbox / f"{event_id}.json"
            replacement_content = '{"writer":"replacement before handle cleanup"}'
            receipt = LocalBridgeOperationTests.make_response_receipt(self, event_id)
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            original_cleanup = ResponseTempFile.cleanup
            temporary_paths = []
            replaced = []

            def replace_before_handle_cleanup(temporary_file):
                if temporary_file.path is not None and not replaced:
                    temporary_paths.append(temporary_file.path)
                    os.unlink(temporary_file.path)
                    temporary_file.path.write_text(replacement_content, encoding="utf-8")
                    replaced.append(True)
                return original_cleanup(temporary_file)

            with patch(
                "eva_local_bridge.git",
                side_effect=LocalBridgeOperationTests.fake_response_git(self, event_id, receipt),
            ):
                with patch.object(ResponseTempFile, "cleanup", new=replace_before_handle_cleanup):
                    imported = relay.import_gpt_responses(inbox)

            self.assertEqual(imported, 1)
            self.assertEqual(replaced, [True])
            self.assertEqual(len(temporary_paths), 1)
            self.assertTrue(temporary_paths[0].is_file())
            self.assertEqual(temporary_paths[0].read_text(encoding="utf-8"), replacement_content)


class LinuxResponseTempFileImporterIntegrationTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux O_TMPFILE importer integration")
    def test_import_uses_unnamed_temp_file_and_publishes_receipt(self):
        import json
        from unittest.mock import patch
        from response_temp_file import ResponseTempFile

        event_id = "9" * 32
        receipt = LocalBridgeResponseImportTests().make_receipt(event_id)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            inbox = root / "inbox"
            relay = Relay(root, "origin")
            listing = f"events/{event_id}.json\nactivations/{event_id}.json"

            def fake_git(repo, *args, timeout=90):
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return listing
                if args[:1] == ("show",):
                    if args[1] == f"origin/results:activations/{event_id}.json":
                        return json.dumps(receipt)
                    if args[1] == f"origin/results:events/{event_id}.json":
                        return json.dumps({"event_id": event_id})
                raise AssertionError(args)

            temporary_files = []
            original_create = ResponseTempFile.create

            def capture_create(parent):
                temporary_file = original_create(parent)
                temporary_files.append(temporary_file)
                return temporary_file

            with patch("eva_local_bridge.git", side_effect=fake_git):
                with patch.object(ResponseTempFile, "create", side_effect=capture_create):
                    imported = relay.import_gpt_responses(inbox)

            self.assertEqual(imported, 1)
            self.assertEqual(len(temporary_files), 1)
            self.assertIsNone(temporary_files[0].path)
            self.assertTrue(temporary_files[0].closed)
            self.assertTrue(temporary_files[0].published)
            self.assertEqual(sorted(path.name for path in root.iterdir()), [".git", "inbox"])
            imported_receipt = json.loads((inbox / f"{event_id}.json").read_text(encoding="utf-8"))
            self.assertEqual(imported_receipt, receipt)


if __name__ == "__main__":
    unittest.main()
