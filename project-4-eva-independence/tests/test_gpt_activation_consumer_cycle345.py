"""Spiral cycle 345: normalize receipt push process-launch failures."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class ReceiptPushLaunchFailureTests(unittest.TestCase):
    def test_push_launch_failure_is_normalized_and_retry_publishes_once(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")

            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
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

            consumer = ActivationConsumer(
                relay_repo=relay,
                state_file=root / "state.json",
                prompt_file=root / "prompt.txt",
                activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "a" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000345",
                "status": "failed",
                "recorded_at": "2027-01-01T05:00:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            first_push_attempts = []

            def fail_push_launch_once(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    first_push_attempts.append(list(args))
                    if len(first_push_attempts) == 1:
                        raise OSError("synthetic git process launch failure")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_push_launch_once,
            ):
                with self.assertRaisesRegex(
                    BridgeError, "activation_receipt_push_failed"
                ):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            local_receipt = relay / relative
            self.assertTrue(local_receipt.is_file())
            self.assertEqual(
                json.loads(local_receipt.read_text(encoding="utf-8"))["event_id"],
                receipt["event_id"],
            )
            self.assertEqual(len(first_push_attempts), 1)
            self.assertEqual(
                git("rev-list", "--count", "origin/results-v2").stdout.strip(),
                "1",
            )
            self.assertEqual(git("status", "--porcelain").stdout, "")

            retry_pushes = []

            def count_retry_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=count_retry_push,
            ):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            self.assertEqual(len(retry_pushes), 1)
            self.assertEqual(
                git("rev-list", "--count", "origin/results-v2").stdout.strip(),
                "2",
            )
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout)["event_id"], receipt["event_id"])
            self.assertEqual(git("status", "--porcelain").stdout, "")


if __name__ == "__main__":
    unittest.main()
