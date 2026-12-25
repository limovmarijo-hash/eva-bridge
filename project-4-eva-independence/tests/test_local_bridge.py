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

    def test_accepts_v2_powershell_envelope_with_verified_script_hash(self):
        import base64
        import hashlib
        task = json.loads(self.make_task(
            schema_version=2,
            operation="powershell_exec",
            parameters={
                "script_base64": base64.b64encode(b"Get-Date").decode("ascii"),
                "sha256": hashlib.sha256(b"Get-Date").hexdigest(),
                "timeout_seconds": 60,
            },
        ))
        parsed = validate_task(json.dumps(task))
        self.assertEqual(parsed["parameters"]["script"], "Get-Date")
        self.assertEqual(parsed["parameters"]["timeout_seconds"], 60)

    def test_rejects_v2_powershell_envelope_with_wrong_hash(self):
        import base64
        task = json.loads(self.make_task(
            schema_version=2,
            operation="powershell_exec",
            parameters={
                "script_base64": base64.b64encode(b"Get-Date").decode("ascii"),
                "sha256": "0" * 64,
                "timeout_seconds": 60,
            },
        ))
        with self.assertRaisesRegex(BridgeError, "powershell_script_hash_mismatch"):
            validate_task(json.dumps(task))

    def test_rejects_arbitrary_shell_operation(self):
        with self.assertRaisesRegex(BridgeError, "operation_not_allowed"):
            validate_task(self.make_task(operation="shell"))

    def test_rejects_any_remote_parameters_for_fixed_operations(self):
        with self.assertRaisesRegex(BridgeError, "parameters_not_supported"):
            validate_task(self.make_task(parameters={"command": "whoami"}))

    def test_accepts_bounded_powershell_script_task(self):
        task = validate_task(self.make_task(
            operation="powershell_exec", parameters={"script": "Get-Date"}
        ))
        self.assertEqual(task["parameters"]["script"], "Get-Date")

    def test_rejects_oversized_powershell_script(self):
        from eva_local_bridge import POWERSHELL_MAX_SCRIPT_BYTES
        with self.assertRaisesRegex(BridgeError, "powershell_script_too_large"):
            validate_task(self.make_task(
                operation="powershell_exec",
                parameters={"script": "x" * (POWERSHELL_MAX_SCRIPT_BYTES + 1)},
            ))

    def test_rejects_extra_powershell_parameters(self):
        with self.assertRaisesRegex(BridgeError, "invalid_powershell_parameters"):
            validate_task(self.make_task(
                operation="powershell_exec",
                parameters={"script": "Get-Date", "timeout": 999999},
            ))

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

    def test_allowlist_is_finite(self):
        self.assertEqual(
            ALLOWED_OPERATIONS,
            {
                "health_check", "powershell_diagnostics", "ollama_list",
                "ollama_running", "run_project_tests", "compile_project", "powershell_exec",
            },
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


class RelayV2QueueTests(unittest.TestCase):
    def make_relay(self, root):
        (root / ".git").mkdir(exist_ok=True)
        return Relay(root, "origin")

    def test_task_paths_read_requests_v2(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            relay = self.make_relay(Path(temp))
            with patch("eva_local_bridge.git", return_value="tasks/" + "a" * 32 + ".json") as mocked:
                self.assertEqual(relay.task_paths(), ["tasks/" + "a" * 32 + ".json"])
            self.assertIn("origin/requests-v2", mocked.call_args.args)

    def test_result_exists_checks_results_v2(self):
        from unittest.mock import Mock, patch
        with tempfile.TemporaryDirectory() as temp:
            relay = self.make_relay(Path(temp))
            with patch("eva_local_bridge._run", return_value=Mock(returncode=0)) as mocked:
                self.assertTrue(relay.result_exists("a" * 32))
            self.assertIn("origin/results-v2:results/" + "a" * 32 + ".json", mocked.call_args.args[0])

    def test_read_task_uses_requests_v2(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            relay = self.make_relay(Path(temp))
            with patch("eva_local_bridge.git", return_value='{"operation":"health_check"}') as mocked:
                relay.read_task("tasks/" + "a" * 32 + ".json")
            self.assertIn("origin/requests-v2:tasks/" + "a" * 32 + ".json", mocked.call_args.args)

    def test_publish_result_uses_results_v2_and_explicit_git_identity(self):
        from unittest.mock import Mock, patch
        with tempfile.TemporaryDirectory() as temp:
            relay = self.make_relay(Path(temp))
            with patch.object(relay, "_switch_and_update") as switch, patch("eva_local_bridge.git") as mocked_git, patch("eva_local_bridge._run", return_value=Mock(returncode=1)):
                relay.publish_result("a" * 32, {"status": "success"})
            self.assertEqual(switch.call_args_list[0].args, ("results-v2",))
            calls = [call.args[1:] for call in mocked_git.call_args_list]
            self.assertTrue(any("user.name=EVA Local Bridge" in call for call in calls))
            self.assertIn(("push", "origin", "results-v2"), calls)
            self.assertIn(("switch", "results"), calls)

    def test_rejects_unsafe_branch_name(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / ".git").mkdir()
            with self.assertRaisesRegex(BridgeError, "invalid_relay_branch"):
                Relay(Path(temp), "origin", requests_branch="../other")


class LocalBridgeOperationTests(unittest.TestCase):
    def test_remote_powershell_is_disabled_without_local_opt_in(self):
        with self.assertRaisesRegex(BridgeError, "remote_powershell_disabled"):
            run_operation("powershell_exec", Path("."), {"script": "Get-Date"})

    def test_remote_powershell_runs_bounded_script_when_enabled(self):
        from subprocess import CompletedProcess
        from unittest.mock import patch
        with patch("eva_local_bridge._powershell_executable", return_value="powershell.exe"), patch(
            "eva_local_bridge._run", return_value=CompletedProcess([], 0, "safe output", "")
        ) as mocked_run:
            result = run_operation(
                "powershell_exec", Path("."), {"script": "Write-Output safe"},
                allow_remote_powershell=True,
            )
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["output"], "safe output")
        self.assertFalse(result["timed_out"])
        self.assertEqual(mocked_run.call_args.kwargs["timeout"], 120)
        self.assertIn("-File", mocked_run.call_args.args[0])

    def test_remote_powershell_output_is_capped(self):
        from subprocess import CompletedProcess
        from unittest.mock import patch
        from eva_local_bridge import POWERSHELL_MAX_OUTPUT_CHARS
        with patch("eva_local_bridge._powershell_executable", return_value="powershell.exe"), patch(
            "eva_local_bridge._run", return_value=CompletedProcess([], 0, "x" * (POWERSHELL_MAX_OUTPUT_CHARS + 100), "")
        ):
            result = run_operation(
                "powershell_exec", Path("."), {"script": "Write-Output x"},
                allow_remote_powershell=True,
            )
        self.assertLessEqual(len(result["output"]), POWERSHELL_MAX_OUTPUT_CHARS + len("\\n[output truncated]"))
        self.assertTrue(result["output"].endswith("[output truncated]"))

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
