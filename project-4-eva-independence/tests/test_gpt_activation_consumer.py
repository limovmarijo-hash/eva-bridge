import datetime as dt
import hashlib
import json
import subprocess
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
        event["created_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=2)).isoformat()
        event["expires_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)).isoformat()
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



    def test_refresh_and_event_listing_use_configured_result_branch(self):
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
            with patch("gpt_activation_consumer._run", return_value="") as run:
                consumer._refresh()
                consumer._event_paths()
            calls = [call.args[0] for call in run.call_args_list]
            self.assertEqual(len(calls), 2)
            self.assertIn("+refs/heads/results-v2:refs/remotes/origin/results-v2", calls[0])
            self.assertEqual(calls[1][-1], "refs/remotes/origin/results-v2")
            self.assertFalse(any("switch" in command or "pull" in command for command in calls))

    def test_publish_receipt_pushes_to_configured_result_branch(self):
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
            receipt = {
                "schema_version": 1, "event_id": "a" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000001",
                "status": "failed", "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            import subprocess
            subprocess_commands = []
            def fake_subprocess(args, **kwargs):
                subprocess_commands.append(args)
                if "ls-tree" in args:
                    return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
                if "diff" in args:
                    return subprocess.CompletedProcess(args, 1, stdout="", stderr="")
                raise AssertionError(args)
            with patch("gpt_activation_consumer.subprocess.run", side_effect=fake_subprocess), \
                 patch("gpt_activation_consumer._run", return_value="") as run:
                consumer._publish_receipt(receipt)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertTrue(any(command[-1] == "HEAD:refs/heads/results-v2" for command in commands))
            self.assertTrue(any("refs/remotes/origin/results-v2" in command for command in subprocess_commands))
            self.assertTrue(any("worktree" in command and "add" in command for command in commands))
            self.assertTrue(any("worktree" in command and "remove" in command for command in commands))

    def test_expired_relay_event_is_persisted_as_expired_without_repeated_rejection(self):
        event = self.event()
        event["created_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=2)).isoformat()
        event["expires_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)).isoformat()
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
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            with patch("gpt_activation_consumer._run", return_value=json.dumps(event)) as run:
                self.assertEqual(consumer.process_one(), "idle")
                self.assertEqual(consumer.process_one(), "idle")
            state = json.loads((root / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["events"][event["event_id"]]["status"], "expired")
            self.assertEqual(run.call_count, 1)


    def test_response_received_state_retries_receipt_without_relaunching_activation(self):
        event = self.event()
        response_text = "Already captured response"
        correlation = "existing-correlation"
        state = {"schema_version": 1, "events": {
            event["event_id"]: {
                "status": "response_received",
                "correlation_id": correlation,
                "response_received_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "response_text": response_text,
                "response_sha256": __import__("hashlib").sha256(response_text.encode("utf-8")).hexdigest(),
            }
        }}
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
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            publish = unittest.mock.Mock(side_effect=[RuntimeError("temporary relay outage"), None])
            consumer._publish_receipt = publish
            with patch.object(consumer, "_read_event") as read_event:
                with self.assertRaises(RuntimeError):
                    consumer.process_one()
                self.assertEqual(consumer.process_one(), "idle")
                read_event.assert_not_called()
            self.assertEqual(publish.call_count, 2)
            self.assertEqual(publish.call_args.args[0]["status"], "response_received")
            self.assertEqual(publish.call_args.args[0]["response_text"], response_text)

    def test_legacy_validator_signature_does_not_raise_unexpected_keyword_typeerror(self):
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
            with patch("gpt_activation_consumer._run", return_value=json.dumps(event)):
                with patch("gpt_activation_consumer.validate_handoff_event", side_effect=lambda raw: json.loads(raw)) as validator:
                    loaded = consumer._read_event(f"events/{event['event_id']}.json")
            self.assertEqual(loaded["event_id"], event["event_id"])
            validator.assert_called_once_with(json.dumps(event))



    def test_receipt_publisher_does_not_commit_unrelated_staged_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bare = root / "origin.git"
            relay = root / "relay"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")

            subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(bare), str(relay)], check=True, capture_output=True)
            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                ).stdout.strip()

            git("config", "user.name", "Consumer Integration Test")
            git("config", "user.email", "consumer-test@localhost")
            git("switch", "-c", "results-v2")
            (relay / "README.md").write_text("relay baseline\\n", encoding="utf-8")
            git("add", "README.md")
            git("commit", "-m", "Initialize relay test branch")
            git("push", "-u", "origin", "results-v2")

            unrelated = relay / "unrelated-staged.txt"
            unrelated.write_text("must remain local\\n", encoding="utf-8")
            git("add", "unrelated-staged.txt")

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            consumer._refresh()
            receipt = {
                "schema_version": 1,
                "event_id": "b" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000002",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            consumer._publish_receipt(receipt)

            remote_tree = subprocess.run(
                ["git", "--git-dir", str(bare), "ls-tree", "-r", "--name-only", "refs/heads/results-v2"],
                check=True, capture_output=True, text=True,
            ).stdout.splitlines()
            staged_local = git("diff", "--cached", "--name-only").splitlines()
            self.assertIn(f"activations/{receipt['event_id']}.json", remote_tree)
            self.assertNotIn("unrelated-staged.txt", remote_tree)
            self.assertIn("unrelated-staged.txt", staged_local)



    def test_new_claim_before_launch_is_resumed_with_same_correlation_id(self):
        event = self.event()
        correlation = "resume-before-launch"
        state = {"schema_version": 1, "events": {
            event["event_id"]: {
                "status": "claimed",
                "consumer_version": 2,
                "correlation_id": correlation,
                "claimed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
        }}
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
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            receipts = []
            consumer._publish_receipt = receipts.append

            def fake_activation(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                used_correlation = args[args.index("-CorrelationId") + 1]
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": used_correlation,
                    "response_text": "Recovered after safe pre-launch restart",
                }), encoding="utf-8")
                return "EVA_GPT_HANDOFF_SUBMITTED\\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

            with patch("gpt_activation_consumer._run", side_effect=fake_activation):
                self.assertEqual(consumer.process_one(), "response_received")
            self.assertEqual(state["events"][event["event_id"]]["status"], "response_received")
            self.assertEqual(state["events"][event["event_id"]]["correlation_id"], correlation)
            self.assertEqual(receipts[0]["correlation_id"], correlation)

    def test_launch_started_state_recovers_persisted_response_without_relaunch(self):
        event = self.event()
        correlation = "resume-after-launch"
        response_text = "Persisted by launcher before consumer crash"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            prompt_file = root / "prompt.txt"
            response_file = root / f"gpt-response-{event['event_id']}.json"
            response_file.write_text(json.dumps({
                "schema_version": 1,
                "correlation_id": correlation,
                "response_text": response_text,
            }), encoding="utf-8")
            state = {"schema_version": 1, "events": {
                event["event_id"]: {
                    "status": "launch_started",
                    "consumer_version": 2,
                    "correlation_id": correlation,
                    "launch_started_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
            }}
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=prompt_file, activation_script=script,
                result_branch="results-v2",
            )
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            receipts = []
            consumer._publish_receipt = receipts.append
            with patch.object(consumer, "_read_event") as read_event:
                with patch("gpt_activation_consumer._run") as run:
                    self.assertEqual(consumer.process_one(), "idle")
                    read_event.assert_not_called()
                    run.assert_not_called()
            record = state["events"][event["event_id"]]
            self.assertEqual(record["status"], "response_received")
            self.assertEqual(record["response_sha256"], hashlib.sha256(response_text.encode("utf-8")).hexdigest())
            self.assertEqual(receipts[0]["response_text"], response_text)
            self.assertEqual(receipts[0]["correlation_id"], correlation)


if __name__ == "__main__":
    unittest.main()
