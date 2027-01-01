"""Spiral cycle 386: completed initial receipt-push RuntimeError is recoverable."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class CompletedInitialPushRuntimeErrorTests(unittest.TestCase):
    def test_completed_initial_push_runtime_error_recovers_and_retry_is_idempotent(self):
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
            original_staged = git("diff", "--cached", "--binary").stdout
            original_unstaged = git("diff", "--binary").stdout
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
                "event_id": "8" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000378",
                "status": "failed",
                "recorded_at": "2027-01-01T15:00:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = 0
            stash_commands = []

            def complete_then_runtime_error(args, *, timeout=60):
                nonlocal push_attempts
                if len(args) > 3 and args[3] == "stash":
                    stash_commands.append(args[4] if len(args) > 4 else "")
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        original_run(args, timeout=timeout)
                        raise RuntimeError("git_or_activation_command_failed")
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=complete_then_runtime_error):
                consumer._publish_receipt(receipt)
            self.assertEqual(push_attempts, 2)

            relative = f"activations/{receipt['event_id']}.json"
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
            self.assertEqual(git("diff", "--cached", "--binary").stdout, original_staged)
            self.assertEqual(git("diff", "--binary").stdout, original_unstaged)
            self.assertEqual(git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2")
            self.assertEqual(stash_commands, ["list", "push", "list", "apply", "list", "drop", "list"])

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

            self.assertEqual(retry_pushes, [])
            self.assertEqual(retry_stash_operations, [])
            self.assertEqual(push_attempts, 2)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                original_status,
            )
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.splitlines(),
                prior_stashes,
            )
            self.assertEqual(
                (relay / "baseline.txt").read_text(encoding="utf-8"),
                "baseline with staged work\n",
            )
            self.assertEqual((relay / "unstaged.txt").read_text(encoding="utf-8"), "unstaged payload\n")
            self.assertEqual((relay / "untracked.txt").read_text(encoding="utf-8"), "untracked payload\n")


if __name__ == "__main__":
    unittest.main()
