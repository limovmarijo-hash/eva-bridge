import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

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

    def test_rejects_expired_handoff_event(self):
        from development_handoff import build_handoff_event
        old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)
        event = build_handoff_event({
            "task_id": "test-789", "objective": "Verify handoff",
            "summary": "Unit test passed", "status": "completed",
            "completed_steps": 1,
        }, now=old)
        with self.assertRaisesRegex(BridgeError, "handoff_expired"):
            validate_handoff_event(json.dumps(event))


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

    def test_rejects_unlisted_desktop_actions(self):
        with self.assertRaisesRegex(BridgeError, "desktop_action_not_allowed"):
            validate_task(self.make_task(
                schema_version=2,
                operation="desktop_action",
                parameters={"action": "screenshot_and_upload"},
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


class RelayGitIdentityTests(unittest.TestCase):
    def test_git_commit_uses_scoped_identity_not_global_config(self):
        from unittest.mock import patch
        from eva_local_bridge import git_commit

        with patch("eva_local_bridge.git") as mocked_git:
            git_commit(Path("relay"), "test receipt")
        args = mocked_git.call_args.args
        self.assertEqual(args[0], Path("relay"))
        self.assertEqual(
            args[1:],
            (
                "-c", "user.name=EVA Local Bridge",
                "-c", "user.email=eva-local-bridge@localhost",
                "commit", "-m", "test receipt",
            ),
        )
        self.assertEqual(mocked_git.call_args.kwargs, {"timeout": 90})

    def test_publish_result_uses_scoped_git_commit_helper(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch("eva_local_bridge.git") as mocked_git:
                with patch("eva_local_bridge.git_commit") as mocked_commit:
                    relay.publish_result("a" * 32, {"status": "success"})
            self.assertEqual(len(mocked_git.call_args_list), 2)
            self.assertEqual(
                mocked_git.call_args_list[0].args,
                (root, "add", "--", f"results/{'a' * 32}.json"),
            )
            self.assertEqual(
                mocked_git.call_args_list[1].args,
                (root, "push", "origin", "results-v2"),
            )
            mocked_commit.assert_called_once_with(
                root, f"Record local bridge result {'a' * 32}"
            )


class LocalBridgeResponseImportTests(unittest.TestCase):
    def make_receipt(self, event_id):
        import hashlib
        import uuid
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        response = "EVA received a correlated GPT response."
        return {
            "schema_version": 1,
            "event_id": event_id,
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


if __name__ == "__main__":
    unittest.main()
