"""Spiral cycle 406: fail closed if post-drop inventory omits a prior stash."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class PostDropPriorStashInventoryTests(unittest.TestCase):
    def test_incomplete_post_drop_inventory_cannot_hide_prior_stash_loss(self):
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

            for name in ("prior-one.txt", "prior-two.txt"):
                (relay / name).write_text(name + "\n", encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", "pre-existing " + name)
            prior_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(prior_stashes), 2)

            (relay / "baseline.txt").write_text(
                "baseline with unstaged work\n", encoding="utf-8"
            )
            (relay / "staged.txt").write_text("staged payload\n", encoding="utf-8")
            git("add", "staged.txt")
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
            event_id = "6" * 32
            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000406",
                "status": "failed",
                "recorded_at": "2027-01-01T20:00:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = 0
            post_apply_inventory_attempts = 0
            post_drop_inventory_attempts = 0
            drop_attempts = 0
            stash_applied = False
            drop_attempted = False
            recovery_stash_sha = None

            def omit_prior_stash_after_real_drop(args, *, timeout=60):
                nonlocal push_attempts, post_apply_inventory_attempts
                nonlocal post_drop_inventory_attempts, drop_attempts
                nonlocal stash_applied, drop_attempted, recovery_stash_sha
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("synthetic initial receipt push rejection")
                    raise AssertionError("final recovery receipt push must not run")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    result = original_run(args, timeout=timeout)
                    recovery_stash_sha = git("stash", "list", "--format=%H").stdout.splitlines()[0]
                    return result
                if len(args) > 4 and args[3] == "stash" and args[4] == "apply":
                    result = original_run(args, timeout=timeout)
                    stash_applied = True
                    return result
                if (
                    stash_applied and len(args) > 5
                    and args[3] == "stash" and args[4] == "list"
                    and args[5] == "--format=%H"
                ):
                    if drop_attempted:
                        post_drop_inventory_attempts += 1
                        actual = original_run(args, timeout=timeout).splitlines()
                        return "\n".join(item for item in actual if item != prior_stashes[0])
                    post_apply_inventory_attempts += 1
                    return original_run(args, timeout=timeout)
                if len(args) > 4 and args[3] == "stash" and args[4] == "drop":
                    drop_attempts += 1
                    drop_attempted = True
                    return original_run(args, timeout=timeout)
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=omit_prior_stash_after_real_drop,
            ):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            self.assertEqual(push_attempts, 1)
            self.assertEqual(post_apply_inventory_attempts, 1)
            self.assertEqual(drop_attempts, 1)
            self.assertEqual(post_drop_inventory_attempts, 1)
            self.assertTrue(stash_applied)
            self.assertTrue(drop_attempted)
            self.assertIsNotNone(recovery_stash_sha)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                original_status,
            )
            actual_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(actual_stashes, prior_stashes)
            self.assertNotIn(recovery_stash_sha, actual_stashes)
            self.assertEqual(
                json.loads(git("show", f"HEAD:activations/{event_id}.json").stdout),
                receipt,
            )
            self.assertEqual(
                git("ls-remote", "origin", "refs/heads/results-v2").stdout.strip(),
                remote_before,
            )


if __name__ == "__main__":
    unittest.main()
