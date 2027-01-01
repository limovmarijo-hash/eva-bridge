"""Spiral cycle 377: completed recovery stash-drop timeout is normalized."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class RecoveryStashDropTimeoutTests(unittest.TestCase):
    def test_completed_recovery_push_timeout_is_normalized_and_retry_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "init", str(relay)], check=True, capture_output=True, text=True)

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
            remote_before = git("rev-parse", "HEAD").stdout.strip()

            for name, payload in (
                ("prior-one.txt", "first prior stash\n"),
                ("prior-two.txt", "second prior stash\n"),
            ):
                (relay / name).write_text(payload, encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", f"pre-existing {name}")
            prior_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(prior_stashes), 2)

            (relay / "baseline.txt").write_text("baseline with staged work\n", encoding="utf-8")
            git("add", "baseline.txt")
            (relay / "unstaged.txt").write_text("unstaged payload\n", encoding="utf-8")
            (relay / "untracked.txt").write_text("untracked payload\n", encoding="utf-8")
            original_status = git("status", "--porcelain", "--untracked-files=all").stdout
            self.assertTrue(original_status)

            consumer = ActivationConsumer(
                relay_repo=relay,
                state_file=root / "state.json",
                prompt_file=root / "prompt.txt",
                activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "6" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000377",
                "status": "failed",
                "recorded_at": "2027-01-01T13:40:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = 0
            stash_push_attempts = 0
            pull_attempts = 0
            apply_attempts = 0
            drop_attempts = 0

            def timeout_after_completed_recovery_push(args, *, timeout=60):
                nonlocal push_attempts, stash_push_attempts, pull_attempts
                nonlocal apply_attempts, drop_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("synthetic initial receipt push rejection")
                    if push_attempts == 2:
                        original_run(args, timeout=timeout)
                        raise subprocess.TimeoutExpired(args, timeout)
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    stash_push_attempts += 1
                if len(args) > 3 and args[3] == "pull":
                    pull_attempts += 1
                if len(args) > 4 and args[3] == "stash" and args[4] == "apply":
                    apply_attempts += 1
                    return original_run(args, timeout=timeout)
                if len(args) > 4 and args[3] == "stash" and args[4] == "drop":
                    drop_attempts += 1
                    result = original_run(args, timeout=timeout)
                    if drop_attempts == 1:
                        raise subprocess.TimeoutExpired(args, timeout)
                    return result
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=timeout_after_completed_recovery_push):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)
                self.assertEqual(str(caught.exception), "activation_receipt_push_failed")

            relative = f"activations/{receipt['event_id']}.json"
            local_receipt = git("show", f"HEAD:{relative}")
            self.assertEqual(json.loads(local_receipt.stdout), receipt)
            self.assertNotEqual(
                git("ls-remote", "origin", "refs/heads/results-v2").stdout.split()[0],
                remote_before,
            )
            self.assertEqual(
                git("ls-remote", "origin", "refs/heads/results-v2").stdout.split()[0],
                git("rev-parse", "HEAD").stdout.strip(),
            )
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                original_status,
            )
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.splitlines(),
                prior_stashes,
            )
            self.assertEqual(push_attempts, 1)
            self.assertEqual(stash_push_attempts, 1)
            self.assertEqual(pull_attempts, 1)
            self.assertEqual(apply_attempts, 1)
            self.assertEqual(drop_attempts, 1)

            retry_pushes = []
            retry_stash_operations = []

            def count_retry_operations(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                if len(args) > 4 and args[3] == "stash":
                    retry_stash_operations.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=count_retry_operations):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout), receipt)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                original_status,
            )
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.splitlines(),
                prior_stashes,
            )
            self.assertEqual(retry_pushes, [])
            self.assertEqual(retry_stash_operations, [])
            self.assertEqual(apply_attempts, 1)
            self.assertEqual(drop_attempts, 1)
            self.assertEqual(
                (relay / "baseline.txt").read_text(encoding="utf-8"),
                "baseline with staged work\n",
            )
            self.assertEqual((relay / "unstaged.txt").read_text(encoding="utf-8"), "unstaged payload\n")
            self.assertEqual((relay / "untracked.txt").read_text(encoding="utf-8"), "untracked payload\n")


if __name__ == "__main__":
    unittest.main()
