"""Spiral cycle 350: normalize recovery stash-list process-launch failure."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class ReceiptRecoveryStashListLaunchFailureTests(unittest.TestCase):
    def test_recovery_stash_list_launch_failure_preserves_work_and_retry_publishes_once(self):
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
            (relay / "tracked.txt").write_text("baseline\\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            baseline = git("rev-parse", "HEAD").stdout.strip()
            remote_baseline = git("rev-parse", "origin/results-v2").stdout.strip()

            (relay / "tracked.txt").write_text(
                "valuable staged modification\\n", encoding="utf-8"
            )
            git("add", "tracked.txt")
            (relay / "untracked.txt").write_text(
                "valuable untracked work\\n", encoding="utf-8"
            )

            consumer = ActivationConsumer(
                relay_repo=relay,
                state_file=root / "state.json",
                prompt_file=root / "prompt.txt",
                activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "f" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000350",
                "status": "failed",
                "recorded_at": "2027-01-01T06:55:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = 0
            stash_list_attempts = 0
            stash_push_attempts = 0
            pull_attempts = 0

            def fail_recovery_stash_list_once(args, *, timeout=60):
                nonlocal push_attempts, stash_list_attempts, stash_push_attempts, pull_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("synthetic initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "list":
                    stash_list_attempts += 1
                    if stash_list_attempts == 1:
                        raise OSError("synthetic recovery stash-list process launch failure")
                if len(args) > 3 and args[3] == "stash" and args[4:5] == ["push"]:
                    stash_push_attempts += 1
                if len(args) > 3 and args[3] == "pull":
                    pull_attempts += 1
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_recovery_stash_list_once,
            ):
                with self.assertRaisesRegex(
                    BridgeError, "activation_receipt_stash_failed"
                ):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            local_head = git("rev-parse", "HEAD").stdout.strip()
            self.assertNotEqual(local_head, baseline)
            self.assertIn(receipt["event_id"], git("show", f"HEAD:{relative}").stdout)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(),
                remote_baseline,
            )
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "M  tracked.txt\\n?? untracked.txt\\n",
            )
            self.assertEqual(git("stash", "list", "--format=%H").stdout, "")
            remote_listing = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", relative],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(remote_listing, "")
            self.assertEqual(push_attempts, 1)
            self.assertEqual(stash_list_attempts, 1)
            self.assertEqual(stash_push_attempts, 0)
            self.assertEqual(pull_attempts, 0)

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
                git("rev-parse", "HEAD").stdout.strip(),
                git("rev-parse", "origin/results-v2").stdout.strip(),
            )
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout), receipt)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "M  tracked.txt\\n?? untracked.txt\\n",
            )
            self.assertEqual(git("stash", "list", "--format=%H").stdout, "")


if __name__ == "__main__":
    unittest.main()
