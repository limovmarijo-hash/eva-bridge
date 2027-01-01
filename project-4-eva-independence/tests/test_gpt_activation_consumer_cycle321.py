"""Spiral cycle 321: recover when receipt staging completed but timed out."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class ReceiptAddTimeoutRecoveryTests(unittest.TestCase):
    def test_completed_add_timeout_retries_without_losing_or_committing_unrelated_work(self):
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
            tracked = relay / "tracked.txt"
            tracked.write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_tracking = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "e" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000028",
                "status": "failed",
                "recorded_at": "2027-01-01T00:55:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            add_calls = []
            pushes = []

            def add_then_timeout(args, *, timeout=60):
                if len(args) > 3 and args[3] == "add":
                    add_calls.append(list(args))
                    original_run(args, timeout=timeout)
                    raise subprocess.TimeoutExpired(cmd=args, timeout=timeout)
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=add_then_timeout):
                with self.assertRaisesRegex(gpt_activation_consumer.BridgeError, "activation_receipt_stage_failed"):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("rev-parse", "origin/results-v2").stdout.strip(), before_tracking)
            self.assertEqual(len(add_calls), 1)
            self.assertEqual(pushes, [])
            staged_after_timeout = git("diff", "--cached", "--binary").stdout
            self.assertIn(relative, git("diff", "--cached", "--name-only").stdout.splitlines())
            self.assertIn(before_staged, staged_after_timeout)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertTrue((relay / relative).is_file())
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")

            def count_retry_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=count_retry_push):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            self.assertEqual(len(pushes), 1)
            self.assertEqual(git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2")
            self.assertEqual(
                json.loads(git("show", f"origin/results-v2:{relative}").stdout)["event_id"],
                receipt["event_id"],
            )
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")


if __name__ == "__main__":
    unittest.main()
