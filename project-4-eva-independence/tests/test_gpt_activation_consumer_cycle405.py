"""Spiral cycle 405: verify recovery stash removal after successful drop."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class RecoveryStashDropNoOpTests(unittest.TestCase):
    def test_successful_drop_that_retains_recovery_stash_fails_closed(self):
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
            remote_before = git("ls-remote", "origin", "refs/heads/results-v2").stdout.strip()

            for name, payload in (
                ("prior-one.txt", "first prior stash\n"),
                ("prior-two.txt", "second prior stash\n"),
            ):
                (relay / name).write_text(payload, encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", f"pre-existing {name}")
            prior_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(prior_stashes), 2)

            (relay / "baseline.txt").write_text(
                "baseline with unstaged work\n", encoding="utf-8"
            )
            (relay / "staged.txt").write_text("staged payload\n", encoding="utf-8")
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text("untracked payload\n", encoding="utf-8")
            original_status = git(
                "status", "--porcelain", "--untracked-files=all"
            ).stdout
            self.assertTrue(original_status)

            consumer = ActivationConsumer(
                relay_repo=relay,
                state_file=root / "state.json",
                prompt_file=root / "prompt.txt",
                activation_script=script,
                result_branch="results-v2",
            )
            event_id = "2" * 32
            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000405",
                "status": "failed",
                "recorded_at": "2027-01-01T19:30:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = 0
            recovery_stash_attempts = 0
            post_apply_inventory_attempts = 0
            post_drop_inventory_attempts = 0
            stash_drop_attempts = 0
            stash_applied = False
            drop_attempted = False
            recovery_stash_sha = None
            forbidden_operations = []

            def report_success_without_dropping(args, *, timeout=60):
                nonlocal push_attempts, recovery_stash_attempts
                nonlocal post_apply_inventory_attempts, post_drop_inventory_attempts
                nonlocal stash_drop_attempts, recovery_stash_sha, stash_applied, drop_attempted
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("synthetic initial receipt push rejection")
                    forbidden_operations.append("recovery receipt push")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    recovery_stash_attempts += 1
                    result = original_run(args, timeout=timeout)
                    recovery_stash_sha = git("stash", "list", "--format=%H").stdout.splitlines()[0]
                    return result
                if len(args) > 4 and args[3] == "stash" and args[4] == "apply":
                    result = original_run(args, timeout=timeout)
                    stash_applied = True
                    return result
                if (
                    stash_applied
                    and len(args) > 5
                    and args[3] == "stash"
                    and args[4] == "list"
                    and args[5] == "--format=%H%x09%gs"
                ):
                    if drop_attempted:
                        post_drop_inventory_attempts += 1
                    else:
                        post_apply_inventory_attempts += 1
                    return original_run(args, timeout=timeout)
                if len(args) > 4 and args[3] == "stash" and args[4] == "drop":
                    stash_drop_attempts += 1
                    drop_attempted = True
                    # Simulate a command wrapper returning success without applying the drop.
                    return ""
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=report_success_without_dropping,
            ):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            self.assertEqual(push_attempts, 1)
            self.assertEqual(recovery_stash_attempts, 1)
            self.assertEqual(post_apply_inventory_attempts, 1)
            self.assertEqual(stash_drop_attempts, 1)
            self.assertEqual(post_drop_inventory_attempts, 2)
            self.assertTrue(stash_applied)
            self.assertTrue(drop_attempted)
            self.assertEqual(forbidden_operations, [])
            self.assertIsNotNone(recovery_stash_sha)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                original_status,
            )
            remaining_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(remaining_stashes, [recovery_stash_sha, *prior_stashes])
            stash_entries = git("stash", "list", "--format=%H%x09%gs").stdout.splitlines()
            self.assertTrue(any(
                line.startswith(recovery_stash_sha + "\t")
                and line.endswith(f"EVA receipt retry {event_id}")
                for line in stash_entries
            ))
            recovery_patch = git(
                "stash", "show", "-p", "--include-untracked", recovery_stash_sha
            ).stdout
            self.assertIn("baseline with unstaged work", recovery_patch)
            self.assertIn("staged payload", recovery_patch)
            self.assertIn("untracked payload", recovery_patch)

            local_receipt = git("show", f"HEAD:activations/{event_id}.json")
            self.assertEqual(json.loads(local_receipt.stdout), receipt)
            self.assertEqual(
                git("ls-remote", "origin", "refs/heads/results-v2").stdout.strip(),
                remote_before,
            )


if __name__ == "__main__":
    unittest.main()
