"""Spiral cycle 347: normalize receipt git-commit process-launch failure."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class ReceiptCommitLaunchFailureTests(unittest.TestCase):
    def test_git_commit_launch_failure_is_normalized_and_retry_publishes_once(self):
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
            (relay / "baseline.txt").write_text("baseline\\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            baseline = git("rev-parse", "HEAD").stdout.strip()
            remote_baseline = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay,
                state_file=root / "state.json",
                prompt_file=root / "prompt.txt",
                activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "c" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000347",
                "status": "failed",
                "recorded_at": "2027-01-01T06:30:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            commit_attempts = []

            def fail_commit_once(args, *, timeout=60):
                if len(args) > 3 and args[3] == "commit":
                    commit_attempts.append(list(args))
                    if len(commit_attempts) == 1:
                        raise OSError("synthetic git commit process launch failure")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_commit_once,
            ):
                with self.assertRaisesRegex(
                    BridgeError, "activation_receipt_commit_failed"
                ):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            local_receipt = relay / relative
            self.assertTrue(local_receipt.is_file())
            self.assertEqual(
                json.loads(local_receipt.read_text(encoding="utf-8"))["event_id"],
                receipt["event_id"],
            )
            self.assertEqual(len(commit_attempts), 1)
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), baseline)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(),
                remote_baseline,
            )
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout.splitlines(),
                [f"A  {relative}"],
            )
            self.assertEqual(
                git("diff", "--cached", "--name-only").stdout.splitlines(),
                [relative],
            )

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
            self.assertEqual(
                git("rev-parse", "HEAD").stdout.strip(),
                git("rev-parse", "origin/results-v2").stdout.strip(),
            )
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout)["event_id"], receipt["event_id"])
            self.assertEqual(git("status", "--porcelain", "--untracked-files=all").stdout, "")


if __name__ == "__main__":
    unittest.main()
