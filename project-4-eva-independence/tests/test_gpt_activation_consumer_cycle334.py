"""Spiral cycle 334: normalize receipt verification timeouts before and after commit."""
"""Spiral cycle 334: normalize receipt show timeouts"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class ReceiptShowFailureTests(unittest.TestCase):
    def test_head_receipt_show_timeout_is_normalized_and_retry_publishes_once(self):
        real_run = subprocess.run
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            real_run(["git", "init", "--bare", str(remote)], check=True,
                     capture_output=True, text=True)
            real_run(["git", "init", str(relay)], check=True,
                     capture_output=True, text=True)

            def git(*args):
                return real_run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            event_id = "f" * 32
            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000042",
                "status": "failed",
                "recorded_at": "2027-01-01T02:30:00+00:00",
            }
            relative = f"activations/{event_id}.json"
            target = relay / relative
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_remote = git("rev-parse", "origin/results-v2").stdout.strip()
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            original_helper = gpt_activation_consumer._run
            pushes = []

            def noop_add_and_track(args, *, timeout=60):
                command = list(args)
                if len(command) > 3 and command[3] == "add":
                    return ""
                if len(command) > 3 and command[3] == "push":
                    pushes.append(command)
                return original_helper(args, timeout=timeout)

            def fail_head_show(args, **kwargs):
                command = list(args)
                if (
                    len(command) > 4
                    and command[0] == "git"
                    and command[3] == "show"
                    and command[4] == f"HEAD:{relative}"
                ):
                    raise subprocess.TimeoutExpired(command, timeout=20)
                return real_run(args, **kwargs)

            with patch("gpt_activation_consumer._run", side_effect=noop_add_and_track):
                with patch("gpt_activation_consumer.subprocess.run", side_effect=fail_head_show):
                    with self.assertRaisesRegex(
                        gpt_activation_consumer.BridgeError,
                        "activation_receipt_stage_failed",
                    ):
                        consumer._publish_receipt(receipt)

            self.assertEqual(pushes, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(), before_remote
            )
            self.assertTrue(target.exists())
            self.assertEqual(
                json.loads(target.read_text(encoding="utf-8")), receipt
            )

            retry_pushes = []

            def track_retry_push(args, *, timeout=60):
                command = list(args)
                if len(command) > 3 and command[3] == "push":
                    retry_pushes.append(command)
                return original_helper(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=track_retry_push):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            self.assertEqual(len(retry_pushes), 1)
            self.assertEqual(git("rev-list", "--count", "HEAD").stdout.strip(), "2")
            self.assertEqual(
                git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2"
            )
            self.assertEqual(
                git("show", f"origin/results-v2:{relative}").stdout.encode("utf-8"),
                target.read_bytes(),
            )
            self.assertEqual(
                git("rev-parse", "HEAD").stdout.strip(),
                git("rev-parse", "origin/results-v2").stdout.strip(),
            )

"""Spiral cycle 334: normalize receipt show timeouts"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class PostCommitReceiptVerificationFailureTests(unittest.TestCase):
    def test_post_commit_show_timeout_is_normalized_and_retry_pushes_once(self):
        real_run = subprocess.run
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            real_run(["git", "init", "--bare", str(remote)], check=True,
                     capture_output=True, text=True)
            real_run(["git", "init", str(relay)], check=True,
                     capture_output=True, text=True)

            def git(*args):
                return real_run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            event_id = "9" * 32
            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000043",
                "status": "failed",
                "recorded_at": "2027-01-01T02:45:00+00:00",
            }
            relative = f"activations/{event_id}.json"
            target = relay / relative
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_remote = git("rev-parse", "origin/results-v2").stdout.strip()
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            original_helper = gpt_activation_consumer._run
            show_calls = []
            pushes = []

            def fail_post_commit_show(args, **kwargs):
                command = list(args)
                if (
                    len(command) > 4
                    and command[0] == "git"
                    and command[3] == "show"
                    and command[4] == f"HEAD:{relative}"
                ):
                    show_calls.append(command)
                    if len(show_calls) == 1:
                    raise subprocess.TimeoutExpired(command, timeout=20)
                return real_run(args, **kwargs)

            def track_push(args, *, timeout=60):
                command = list(args)
                if len(command) > 3 and command[3] == "push":
                    pushes.append(command)
                return original_helper(args, timeout=timeout)

            with patch("gpt_activation_consumer.subprocess.run", side_effect=fail_post_commit_show):
                with patch("gpt_activation_consumer._run", side_effect=track_push):
                    with self.assertRaisesRegex(
                        gpt_activation_consumer.BridgeError,
                        "activation_receipt_commit_failed",
                    ):
                        consumer._publish_receipt(receipt)

            local_head = git("rev-parse", "HEAD").stdout.strip()
            self.assertNotEqual(local_head, before_head)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(), before_remote
            )
            self.assertEqual(len(pushes), 0)
            self.assertEqual(len(show_calls), 1)
            self.assertEqual(
                git("show", f"HEAD:{relative}").stdout,
                target.read_bytes().decode("utf-8"),
            )
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), receipt)

            retry_pushes = []

            def track_retry_push(args, *, timeout=60):
                command = list(args)
                if len(command) > 3 and command[3] == "push":
                    retry_pushes.append(command)
                return original_helper(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=track_retry_push):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            self.assertEqual(len(retry_pushes), 1)
            self.assertEqual(git("rev-list", "--count", "HEAD").stdout.strip(), "2")
            self.assertEqual(git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2")
            self.assertEqual(
                git("show", f"origin/results-v2:{relative}").stdout.encode("utf-8"),
                target.read_bytes(),
            )
            self.assertEqual(
                git("rev-parse", "HEAD").stdout.strip(),
                git("rev-parse", "origin/results-v2").stdout.strip(),
            )

if __name__ == "__main__":
    unittest.main()
