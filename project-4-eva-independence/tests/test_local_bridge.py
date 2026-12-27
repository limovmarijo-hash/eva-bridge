import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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
            self.assertTrue(any(args[-3:] == ("merge", "--ff-only", "origin/results-v2") for args in calls))
            self.assertFalse(any(args and args[0] == "pull" for args in calls))

    def test_task_paths_reads_v2_requests_branch_directory(self):
        from unittest.mock import patch
        task_id = "f1a9c2d7e4b64830a5c9d1e7f2b60384"
        listing = "\\n".join([
            f"requests-v2/{task_id}.json",
            f"tasks/{task_id}.json",
            f"requests-v2/{'g' * 32}.json",
            "requests-v2/README.md",
            f"other-branch/{task_id}.json",
        ])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with patch("eva_local_bridge.git", return_value=listing):
                self.assertEqual(relay.task_paths(), [f"requests-v2/{task_id}.json"])

    def test_task_paths_escapes_configured_branch_name(self):
        from unittest.mock import patch
        task_id = "a" * 32
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            relay = Relay(root, "origin", "feature/requests-v2", "results-v2")
            with patch("eva_local_bridge.git", return_value=f"feature/requests-v2/{task_id}.json"):
                self.assertEqual(relay.task_paths(), [f"feature/requests-v2/{task_id}.json"])

    def test_rejects_unsafe_relay_branch_names(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(BridgeError, "invalid_relay_branch"):
                Relay(Path(temp), "origin", "../requests", "results")

    def test_local_result_is_detected_before_task_reexecution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            (root / "results").mkdir()
            task_id = "f" * 32
            (root / "results" / f"{task_id}.json").write_text(
                json.dumps({"task_id": task_id, "status": "success"}),
                encoding="utf-8",
            )
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            self.assertTrue(relay.local_result_exists(task_id))

    def test_git_failure_logs_sanitized_stderr(self):
        from subprocess import CompletedProcess
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            with patch("eva_local_bridge._run", return_value=CompletedProcess(
                args=["git"], returncode=128, stdout="", stderr="fatal: unable to access https://user:token@example.invalid/repo"
            )):
                with self.assertLogs("eva_local_bridge", level="ERROR") as captured:
                    with self.assertRaisesRegex(BridgeError, "git_operation_failed"):
                        from eva_local_bridge import git
                        git(Path(temp), "fetch", "origin")
        message = " ".join(captured.output)
        self.assertIn("git_command_failed", message)
        self.assertIn("[redacted]", message)
        self.assertNotIn("user:token", message)

    def test_local_result_with_wrong_task_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            (root / "results").mkdir()
            task_id = "f" * 32
            (root / "results" / f"{task_id}.json").write_text(
                json.dumps({"task_id": "e" * 32}),
                encoding="utf-8",
            )
            relay = Relay(root, "origin", "requests-v2", "results-v2")
            with self.assertRaisesRegex(BridgeError, "local_result_task_mismatch"):
                relay.local_result_exists(task_id)


class RelayGitRecoveryIntegrationTests(unittest.TestCase):
    def test_failed_result_push_is_recovered_without_rewriting_result(self):
        import subprocess
        from unittest.mock import patch

        def run_git(cwd, *args):
            return subprocess.run(
                ["git", *args], cwd=cwd, check=True,
                text=True, capture_output=True,
            )

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            remote = root / "relay.git"
            work = root / "bridge"
            run_git(root, "init", "--bare", str(remote))
            run_git(root, "init", str(work))
            run_git(work, "config", "user.name", "Bridge Test")
            run_git(work, "config", "user.email", "bridge-test@example.invalid")
            run_git(work, "remote", "add", "origin", str(remote))

            run_git(work, "switch", "--orphan", "results-v2")
            (work / "README.md").write_text("results\n", encoding="utf-8")
            run_git(work, "add", "README.md")
            run_git(work, "commit", "-m", "Initialize results")
            run_git(work, "push", "-u", "origin", "results-v2")

            run_git(work, "switch", "--orphan", "requests-v2")
            (work / "README.md").write_text("requests\n", encoding="utf-8")
            run_git(work, "add", "README.md")
            run_git(work, "commit", "-m", "Initialize requests")
            run_git(work, "push", "-u", "origin", "requests-v2")
            run_git(work, "switch", "results-v2")

            relay = Relay(work, "origin", "requests-v2", "results-v2")
            task_id = "a" * 32
            result = {"schema_version": 1, "task_id": task_id, "status": "success"}
            with patch.object(relay, "_push_result_branch", side_effect=BridgeError("simulated_push_failure")):
                with self.assertRaisesRegex(BridgeError, "simulated_push_failure"):
                    relay.publish_result(task_id, result)

            local_record = (work / "results" / f"{task_id}.json").read_text(encoding="utf-8")
            self.assertTrue(relay.local_result_exists(task_id))

            # A later poll must publish the existing record, not replace it or rerun the task.
            relay.publish_result(task_id, None)
            self.assertEqual(
                (work / "results" / f"{task_id}.json").read_text(encoding="utf-8"),
                local_record,
            )
            remote_record = run_git(
                root, "--git-dir", str(remote), "show", f"results-v2:results/{task_id}.json"
            ).stdout
            self.assertEqual(json.loads(remote_record), result)

            other = root / "other-clone"
            run_git(root, "clone", str(remote), str(other))
            run_git(other, "config", "user.name", "Remote Writer")
            run_git(other, "config", "user.email", "remote-writer@example.invalid")
            run_git(other, "switch", "results-v2")
            (other / "external.txt").write_text("remote update\n", encoding="utf-8")
            run_git(other, "add", "external.txt")
            run_git(other, "commit", "-m", "Advance remote results")
            run_git(other, "push", "origin", "results-v2")

            relay.refresh()
            self.assertTrue((work / "external.txt").is_file())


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
