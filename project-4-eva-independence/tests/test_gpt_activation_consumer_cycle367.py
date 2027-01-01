"""Spiral cycle 367: reconcile stash creation when the wrapper reports a late failure."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class AmbiguousRecoveryStashPushTests(unittest.TestCase):
    def test_stash_push_wrapper_failure_after_git_success_restores_work_and_publishes_once(self):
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
            (relay / "tracked.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            baseline = git("rev-parse", "HEAD").stdout.strip()

            (relay / "tracked.txt").write_text(
                "valuable staged modification\n", encoding="utf-8"
            )
            git("add", "tracked.txt")
            (relay / "untracked.txt").write_text(
                "valuable untracked work\n", encoding="utf-8"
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
                "event_id": "7" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000367",
                "status": "failed",
                "recorded_at": "2027-01-01T10:30:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            initial_push_attempts = 0
            recovery_stash_push_attempts = 0
            published_push_attempts = 0

            def report_late_stash_push_failure(args, *, timeout=60):
                nonlocal initial_push_attempts
                nonlocal recovery_stash_push_attempts
                nonlocal published_push_attempts
                if len(args) > 3 and args[3] == "push":
                    published_push_attempts += 1
                    if published_push_attempts == 1:
                        initial_push_attempts += 1
                        raise RuntimeError("synthetic initial receipt push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    recovery_stash_push_attempts += 1
                    result = original_run(args, timeout=timeout)
                    if recovery_stash_push_attempts == 1:
                        raise RuntimeError("synthetic wrapper failure after successful stash push")
                    return result
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=report_late_stash_push_failure,
            ):
                consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            git("fetch", "origin")
            self.assertNotEqual(git("rev-parse", "HEAD").stdout.strip(), baseline)
            self.assertEqual(
                git("rev-parse", "HEAD").stdout.strip(),
                git("rev-parse", "origin/results-v2").stdout.strip(),
            )
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout), receipt)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "M  tracked.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "tracked.txt").read_text(encoding="utf-8"),
                "valuable staged modification\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "valuable untracked work\n",
            )
            self.assertEqual(git("stash", "list", "--format=%H").stdout, "")
            self.assertEqual(initial_push_attempts, 1)
            self.assertEqual(recovery_stash_push_attempts, 1)
            self.assertEqual(published_push_attempts, 2)


if __name__ == "__main__":
    unittest.main()
