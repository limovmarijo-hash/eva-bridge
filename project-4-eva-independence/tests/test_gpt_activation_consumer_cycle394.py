"""Spiral cycle 394: completed recovery stash inventory RuntimeError retains the stash."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class PostApplyStashInventoryRuntimeErrorTests(unittest.TestCase):
    def test_completed_apply_then_stash_inventory_runtimeerror_preserves_work_and_retry_publishes_once(self):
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
                ("prior-one.txt", "first prior stash\n"),
                ("prior-two.txt", "second prior stash\n"),
            )
            for name, payload in prior_payloads:
                (relay / name).write_text(payload, encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", f"pre-existing {name}")
            prior_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(prior_stashes), 2)

            (relay / "baseline.txt").write_text("baseline with unstaged work\n", encoding="utf-8")
            (relay / "staged.txt").write_text("staged payload\n", encoding="utf-8")
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text("untracked payload\n", encoding="utf-8")
            original_status = git("status", "--porcelain", "--untracked-files=all").stdout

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
                "correlation_id": "00000000-0000-4000-8000-000000000392",
                "status": "failed",
                "recorded_at": "2027-01-01T16:40:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = 0
            apply_attempts = 0
            stash_list_attempts = 0

            def runtimeerror_after_completed_stash_inventory(args, *, timeout=60):
                nonlocal push_attempts, apply_attempts, stash_list_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("synthetic initial receipt push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "apply":
                    apply_attempts += 1
                    return original_run(args, timeout=timeout)
                if len(args) > 4 and args[3] == "stash" and args[4] == "list":
                    stash_list_attempts += 1
                    result = original_run(args, timeout=timeout)
                    if stash_list_attempts == 3:
                        raise RuntimeError("synthetic_runtimeerror_after_completed_stash_inventory")
                    return result
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=runtimeerror_after_completed_stash_inventory):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)
                self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
                self.assertEqual(
                    git("status", "--porcelain", "--untracked-files=all").stdout,
                    original_status,
                )
                current_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
                self.assertEqual(len(current_stashes), 3)
                self.assertEqual(current_stashes[1:], prior_stashes)
                recovery_stash = current_stashes[0]
                stash_patch = git("stash", "show", "-p", "--include-untracked", recovery_stash).stdout
                for marker in (
                    "baseline with unstaged work",
                    "staged payload",
                    "untracked payload",
                ):
                    self.assertIn(marker, stash_patch)
                self.assertEqual(apply_attempts, 1)
                self.assertEqual(stash_list_attempts, 3)
                self.assertEqual(push_attempts, 1)
                local_receipt = git("show", "HEAD:activations/" + receipt["event_id"] + ".json")
                self.assertEqual(json.loads(local_receipt.stdout), receipt)
                self.assertEqual(
                    git("ls-remote", "origin", "refs/heads/results-v2").stdout.split()[0],
                    remote_before,
                )

                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            published = git(
                "show",
                "origin/results-v2:activations/" + receipt["event_id"] + ".json",
            )
            self.assertEqual(json.loads(published.stdout), receipt)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                original_status,
            )
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.splitlines(),
                current_stashes,
            )
            self.assertEqual(apply_attempts, 1)
            self.assertEqual(stash_list_attempts, 3)
            self.assertEqual(push_attempts, 2)


if __name__ == "__main__":
    unittest.main()
