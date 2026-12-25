import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from development_handoff import build_handoff_event
from gpt_activation_consumer import ActivationConsumer, EVENT_RE, build_activation_prompt, configure_logging


class ActivationConsumerTests(unittest.TestCase):
    def test_configure_logging_persists_consumer_status(self):
        with tempfile.TemporaryDirectory() as temp:
            log_file = configure_logging(Path(temp) / "consumer.log")
            import logging
            logging.getLogger("gpt_activation_consumer").info("activation_consumer status=response_received")
            for handler in logging.getLogger().handlers:
                handler.flush()
            self.assertTrue(log_file.is_file())
            self.assertIn("activation_consumer status=response_received", log_file.read_text(encoding="utf-8"))

    def event(self):
        return build_handoff_event({
            "task_id": "activation-test-1",
            "objective": "Verify reciprocal development",
            "summary": "Completed one bounded task and recorded the result",
            "status": "completed",
            "completed_steps": 2,
        })

    def test_event_path_pattern_matches_exact_immutable_event_name(self):
        event = self.event()
        self.assertIsNotNone(EVENT_RE.fullmatch(f"events/{event['event_id']}.json"))
        self.assertIsNone(EVENT_RE.fullmatch(f"events/{event['event_id']}.txt"))

    def test_prompt_contains_event_and_safety_constraints(self):
        prompt = build_activation_prompt(self.event(), "corr-123")
        self.assertIn("activation-test-1", prompt)
        self.assertIn("Ne spajaj PR u main", prompt)
        self.assertIn("free-only", prompt)
        self.assertIn("EVA_GPT_RESPONSE_BEGIN:corr-123", prompt)
        self.assertIn("EVA_GPT_RESPONSE_END:corr-123", prompt)

    def test_consumer_records_claim_before_activation_and_receipt_after(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            state = {"schema_version": 1, "events": {}}
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            receipts = []
            consumer._publish_receipt = receipts.append

            def fake_activation(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                correlation = args[args.index("-CorrelationId") + 1]
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": correlation,
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "response_text": "Verified test response",
                }), encoding="utf-8")
                return "EVA_GPT_HANDOFF_SUBMITTED\\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

            with patch("gpt_activation_consumer._run", side_effect=fake_activation):
                self.assertEqual(consumer.process_one(), "response_received")
            self.assertEqual(state["events"][event["event_id"]]["status"], "response_received")
            self.assertEqual(state["events"][event["event_id"]]["response_text"], "Verified test response")
            self.assertEqual(receipts[0]["status"], "response_received")
            self.assertEqual(receipts[0]["response_text"], "Verified test response")
            self.assertTrue((root / "prompt.txt").exists())


    def test_persisted_correlated_response_survives_launcher_nonzero_exit(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            state = {"schema_version": 1, "events": {}}
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            receipts = []
            consumer._publish_receipt = receipts.append

            def failed_after_persisting_response(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                correlation = args[args.index("-CorrelationId") + 1]
                now = dt.datetime.now(dt.timezone.utc).isoformat()
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": correlation,
                    "submitted_at": now,
                    "captured_at": now,
                    "response_text": "Durably captured despite launcher exit",
                }), encoding="utf-8")
                raise RuntimeError("simulated post-capture PowerShell failure")

            with patch("gpt_activation_consumer._run", side_effect=failed_after_persisting_response):
                self.assertEqual(consumer.process_one(), "response_received")
            record = state["events"][event["event_id"]]
            self.assertEqual(record["status"], "response_received")
            self.assertEqual(record["response_text"], "Durably captured despite launcher exit")
            self.assertTrue(record["response_verified"])
            self.assertEqual(receipts[0]["status"], "response_received")
            self.assertEqual(receipts[0]["response_text"], "Durably captured despite launcher exit")

    def test_response_with_wrong_correlation_is_not_accepted(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            state = {"schema_version": 1, "events": {}}
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            receipts = []
            consumer._publish_receipt = receipts.append

            def fake_activation(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": "wrong-correlation",
                    "response_text": "Not this event's answer",
                }), encoding="utf-8")
                return "EVA_GPT_HANDOFF_SUBMITTED\\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

            with patch("gpt_activation_consumer._run", side_effect=fake_activation):
                self.assertEqual(consumer.process_one(), "submitted_attempted")
            self.assertFalse(state["events"][event["event_id"]].get("response_verified", False))
            self.assertNotIn("response_text", state["events"][event["event_id"]])
            self.assertEqual(receipts[0]["status"], "submitted_attempted")

    def test_claimed_event_is_not_replayed_after_uncertain_crash(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            state = {"schema_version": 1, "events": {
                event["event_id"]: {"status": "claimed", "correlation_id": "prior"}
            }}
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            with patch("gpt_activation_consumer._run") as run:
                self.assertEqual(consumer.process_one(), "idle")
                run.assert_not_called()

    def test_submitted_receipt_is_retried_without_relaunching_gpt(self):
        event = self.event()
        correlation = "prior-correlation"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            state = {"schema_version": 1, "events": {
                event["event_id"]: {
                    "status": "submitted_attempted",
                    "correlation_id": correlation,
                    "submitted_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
            }}
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            receipts = []
            consumer._publish_receipt = receipts.append
            with patch.object(consumer, "_read_event") as read_event:
                self.assertEqual(consumer.process_one(), "idle")
                read_event.assert_not_called()
            self.assertEqual(len(receipts), 1)
            self.assertEqual(receipts[0]["correlation_id"], correlation)

    def test_existing_remote_receipt_prevents_duplicate_activation(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            consumer._state = lambda: {"schema_version": 1, "events": {}}
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: True
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            with patch.object(consumer, "_read_event") as read_event:
                self.assertEqual(consumer.process_one(), "idle")
                read_event.assert_not_called()
            self.assertFalse((root / "prompt.txt").exists())

    def test_expired_event_is_not_activated(self):
        event = self.event()
        event["expires_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=1)).isoformat()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            state = {"schema_version": 1, "events": {}}
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            self.assertEqual(consumer.process_one(), "idle")
            self.assertEqual(state["events"][event["event_id"]]["status"], "expired")


    def test_configured_result_branch_is_used_for_fetch_and_event_listing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            calls = []
            with patch("gpt_activation_consumer._run", side_effect=lambda args, timeout=60: calls.append(args) or ""):
                consumer._refresh()
                consumer._event_paths()
            flattened = [" ".join(args) for args in calls]
            self.assertTrue(any("refs/heads/results-v2:refs/remotes/origin/results-v2" in item for item in flattened))
            self.assertTrue(any("switch results-v2" in item for item in flattened))
            self.assertTrue(any("pull --ff-only origin results-v2" in item for item in flattened))
            self.assertTrue(any("ls-tree -r --name-only origin/results-v2" in item for item in flattened))

    def test_configured_result_branch_is_used_for_receipt_lookup_and_push(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            import subprocess
            run_calls = []
            completed = [
                subprocess.CompletedProcess(["git"], 0, "", ""),
                subprocess.CompletedProcess(["git"], 0, "", ""),
                subprocess.CompletedProcess(["git"], 1, "", ""),
            ]
            with patch("gpt_activation_consumer.subprocess.run", side_effect=completed) as run_mock:
                with patch("gpt_activation_consumer._run", side_effect=lambda args, timeout=60: run_calls.append(args) or ""):
                    self.assertFalse(consumer._receipt_exists(event["event_id"]))
                    consumer._publish_receipt({
                        "schema_version": 1,
                        "event_id": event["event_id"],
                        "correlation_id": "00000000-0000-4000-8000-000000000001",
                        "status": "failed",
                        "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    })
            self.assertIn("origin/results-v2", run_mock.call_args_list[0].args[0])
            flattened = [" ".join(args) for args in run_calls]
            self.assertTrue(any("HEAD:results-v2" in item for item in flattened))
            self.assertTrue(any("user.name=EVA GPT Handoff Consumer" in args for args in run_calls))
            self.assertTrue(any("user.email=eva-gpt-handoff@localhost" in args for args in run_calls))


    def test_git_roundtrip_publishes_receipt_to_configured_v2_branch(self):
        import hashlib
        import shutil
        import subprocess

        git_executable = shutil.which("git")
        if not git_executable:
            self.skipTest("git executable is unavailable")

        event = self.event()
        correlation = "9e8e1f1d-a904-4136-9eb0-70766dfa5595"
        response_text = "Staging Git receipt roundtrip"
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        receipt = {
            "schema_version": 1,
            "event_id": event["event_id"],
            "correlation_id": correlation,
            "status": "response_received",
            "recorded_at": now,
            "response_received_at": now,
            "response_sha256": hashlib.sha256(response_text.encode("utf-8")).hexdigest(),
            "response_text": response_text,
        }

        def git(*args, cwd=None):
            return subprocess.run(
                [git_executable, *args], cwd=cwd, check=True,
                text=True, encoding="utf-8", capture_output=True,
            )

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            remote = root / "relay.git"
            seed = root / "seed"
            clone = root / "consumer-relay"
            git("init", "--bare", str(remote))
            git("init", str(seed))
            git("config", "user.name", "Test Seed", cwd=seed)
            git("config", "user.email", "seed@example.invalid", cwd=seed)
            (seed / "README.md").write_text("v2 relay test\n", encoding="utf-8")
            git("add", "README.md", cwd=seed)
            git("commit", "-m", "Seed results-v2", cwd=seed)
            git("branch", "-M", "results-v2", cwd=seed)
            git("remote", "add", "origin", str(remote), cwd=seed)
            git("push", "-u", "origin", "results-v2", cwd=seed)
            git("clone", "--branch", "results-v2", "--single-branch", str(remote), str(clone))

            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=clone, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            consumer._refresh()
            consumer._publish_receipt(receipt)

            stored = git(
                "--git-dir", str(remote),
                "show", f"refs/heads/results-v2:activations/{event['event_id']}.json",
            ).stdout
            self.assertEqual(json.loads(stored), receipt)
            branches = git("--git-dir", str(remote), "branch", "--list").stdout
            self.assertIn("results-v2", branches)
            self.assertNotIn("results\n", branches)


if __name__ == "__main__":
    unittest.main()
