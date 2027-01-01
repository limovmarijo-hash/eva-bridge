"""Spiral cycle 380: completed initial receipt commit timeout is normalized."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class InitialReceiptCommitTimeoutTests(unittest.TestCase):
    def test_completed_initial_commit_timeout_preserves_local_work_and_retry_pushes_once(self):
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
            git("fetch", "origin")

            # Keep unrelated staged, unstaged, and untracked work outside the
            # receipt-only commit and prove it survives the ambiguous outcome.
            (relay / "baseline.txt").write_text("baseline staged work\n", encoding="utf-8")
            git("add", "baseline.txt")
            (relay / "baseline.txt").write_text("baseline staged plus unstaged work\n", encoding="utf-8")
            (relay / "staged.txt").write_text("unrelated staged payload\n", encoding="utf-8")
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text("untracked payload\n", encoding="utf-8")
            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()

            receipt = {
                "schema_version": 1,
                "event_id": "8" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000380",
                "status": "failed",
                "recorded_at": "2027-01-01T14:40:00+00:00",
            }
            consumer = ActivationConsumer(
                relay_repo=relay,
                state_file=root / "state.json",
                prompt_file=root / "prompt.txt",
                activation_script=script,
                result_branch="results-v2",
            )
            original_run = gpt_activation_consumer._run
            commit_attempts = []

            def complete_commit_then_timeout(args, *, timeout=60):
                if len(args) > 3 and args[3] == "commit":
                    commit_attempts.append(list(args))
                    if len(commit_attempts) == 1:
                        original_run(args, timeout=timeout)
                        raise subprocess.TimeoutExpired(args, timeout=timeout)
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=complete_commit_then_timeout,
            ):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)
            self.assertEqual(str(caught.exception), "activation_receipt_commit_failed")
            self.assertEqual(len(commit_attempts), 1)

            relative = f"activations/{receipt['event_id']}.json"
            local_receipt = git("show", f"HEAD:{relative}")
            self.assertEqual(json.loads(local_receipt.stdout), receipt)
            self.assertNotEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("rev-list", "--count", "HEAD").stdout.strip(), "2")
            staged_paths = git("diff", "--cached", "--name-only").stdout.splitlines()
            self.assertIn("baseline.txt", staged_paths)
            self.assertIn("staged.txt", staged_paths)
            self.assertNotIn(relative, staged_paths)
            self.assertEqual(git("status", "--porcelain", "--untracked-files=all").stdout, before_status)
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(
                git("ls-tree", "-r", "--name-only", "origin/results-v2", "--", relative).stdout,
                "",
            )

            retry_adds = []
            retry_commits = []
            pushes = []
            stash_operations = []

            def observe_retry(args, *, timeout=60):
                if len(args) > 3 and args[3] == "add":
                    retry_adds.append(list(args))
                if len(args) > 3 and args[3] == "commit":
                    retry_commits.append(list(args))
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                if len(args) > 4 and args[3] == "stash":
                    stash_operations.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=observe_retry):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout), receipt)
            self.assertEqual(len(retry_adds), 1)
            self.assertEqual(retry_commits, [])
            self.assertEqual(len(pushes), 1)
            self.assertEqual(stash_operations, [])
            self.assertEqual(git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2")
            self.assertEqual(git("status", "--porcelain", "--untracked-files=all").stdout, before_status)
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual((relay / "untracked.txt").read_text(encoding="utf-8"), "untracked payload\n")


if __name__ == "__main__":
    unittest.main()
