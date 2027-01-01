"""Spiral cycle 384: completed initial receipt add RuntimeError is recoverable."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class CompletedInitialAddRuntimeErrorTests(unittest.TestCase):
    def test_completed_initial_add_runtime_error_retries_without_losing_work(self):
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

            # Seed two existing stash identities; neither may be consumed.
            (relay / "baseline.txt").write_text("pre-existing stash one", encoding="utf-8")
            git("stash", "push", "-m", "pre-existing-one")
            (relay / "baseline.txt").write_text("pre-existing stash two", encoding="utf-8")
            git("stash", "push", "-m", "pre-existing-two")

            # Preserve unrelated staged, unstaged and untracked work.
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
            before_remote = git("rev-parse", "origin/results-v2").stdout.strip()
            self.assertEqual(len(before_stashes.splitlines()), 2)

            receipt = {
                "schema_version": 1,
                "event_id": "4" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000384",
                "status": "failed",
                "recorded_at": "2027-01-01T15:18:00+00:00",
            }
            consumer = ActivationConsumer(
                relay_repo=relay,
                state_file=root / "state.json",
                prompt_file=root / "prompt.txt",
                activation_script=script,
                result_branch="results-v2",
            )
            original_run = gpt_activation_consumer._run
            add_attempts = []
            failure_stash_operations = []

            def complete_add_then_runtime_error(args, *, timeout=60):
                if len(args) > 3 and args[3] == "stash":
                    failure_stash_operations.append(list(args))
                if len(args) > 3 and args[3] == "add":
                    add_attempts.append(list(args))
                    if len(add_attempts) == 1:
                        original_run(args, timeout=timeout)
                        raise RuntimeError("git_or_activation_command_failed")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=complete_add_then_runtime_error,
            ):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)

            self.assertEqual(str(caught.exception), "activation_receipt_stage_failed")
            self.assertEqual(len(add_attempts), 1)
            self.assertEqual(failure_stash_operations, [])

            relative = f"activations/{receipt['event_id']}.json"
            target = relay / relative
            expected_bytes = target.read_bytes()
            self.assertEqual(json.loads(expected_bytes.decode("utf-8")), receipt)
            staged_paths = git("diff", "--cached", "--name-only").stdout.splitlines()
            self.assertIn("baseline.txt", staged_paths)
            self.assertIn("staged.txt", staged_paths)
            self.assertIn(relative, staged_paths)
            unrelated_staged = git(
                "diff", "--cached", "--binary", "HEAD", "--", "baseline.txt", "staged.txt"
            ).stdout
            self.assertEqual(unrelated_staged, before_staged)
            self.assertEqual(git("show", f":{relative}").stdout.encode("utf-8"), expected_bytes)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("rev-parse", "origin/results-v2").stdout.strip(), before_remote)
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
                if len(args) > 3 and args[3] == "stash":
                    stash_operations.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=observe_retry):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout), receipt)
            self.assertEqual(len(retry_adds), 1)
            self.assertEqual(len(retry_commits), 1)
            self.assertEqual(len(pushes), 1)
            self.assertEqual(stash_operations, [])
            self.assertEqual(git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2")
            self.assertEqual(
                git("show", "--format=", "--name-only", "HEAD").stdout.strip(),
                relative,
            )
            self.assertEqual(git("status", "--porcelain", "--untracked-files=all").stdout, before_status)
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual((relay / "untracked.txt").read_text(encoding="utf-8"), "untracked payload\n")


if __name__ == "__main__":
    unittest.main()
