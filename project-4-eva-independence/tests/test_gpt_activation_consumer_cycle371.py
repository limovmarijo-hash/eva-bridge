"""Spiral cycle 371: pre-stash inventory timeout leaves local work untouched."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class PriorStashInventoryTimeoutTests(unittest.TestCase):
    def test_timeout_before_stash_push_preserves_work_and_retry_publishes_once(self):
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

            prior_payloads = (
                ("prior-one.txt", "first pre-existing stash payload\n"),
                ("prior-two.txt", "second pre-existing stash payload\n"),
            )
            for name, payload in prior_payloads:
                (relay / name).write_text(payload, encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", f"pre-existing {name}")
            prior_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(prior_stashes), 2)

            (relay / "baseline.txt").write_text("baseline with unstaged work\n", encoding="utf-8")
            (relay / "staged.txt").write_text("receipt retry staged payload\n", encoding="utf-8")
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text("receipt retry untracked payload\n", encoding="utf-8")
            original_status = git("status", "--porcelain", "--untracked-files=all").stdout

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1, "event_id": "8" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000371",
                "status": "failed", "recorded_at": "2027-01-01T11:30:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = 0
            stash_inventory_attempts = 0

            def timeout_before_stash_push(args, *, timeout=60):
                nonlocal push_attempts, stash_inventory_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("synthetic initial receipt push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "list":
                    stash_inventory_attempts += 1
                    if stash_inventory_attempts == 1:
                        raise subprocess.TimeoutExpired(args, timeout)
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=timeout_before_stash_push):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)
                self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
                self.assertEqual(git("status", "--porcelain", "--untracked-files=all").stdout, original_status)
                self.assertEqual(git("stash", "list", "--format=%H").stdout.splitlines(), prior_stashes)
                self.assertEqual(stash_inventory_attempts, 1)
                self.assertEqual(push_attempts, 1)
                local_receipt = git("show", f"HEAD:activations/{receipt['event_id']}.json")
                self.assertEqual(json.loads(local_receipt.stdout), receipt)
                self.assertEqual(
                    git("ls-remote", "origin", "refs/heads/results-v2").stdout.split()[0],
                    remote_before,
                )
                consumer._publish_receipt(receipt)
            git("fetch", "origin")
            published = git("show", f"origin/results-v2:activations/{receipt['event_id']}.json")
            self.assertEqual(json.loads(published.stdout), receipt)
            self.assertEqual(git("status", "--porcelain", "--untracked-files=all").stdout, original_status)
            self.assertEqual(git("stash", "list", "--format=%H").stdout.splitlines(), prior_stashes)
            self.assertEqual(stash_inventory_attempts, 1)
            self.assertEqual(push_attempts, 2)


if __name__ == "__main__":
    unittest.main()
