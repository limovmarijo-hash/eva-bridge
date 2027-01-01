"""Spiral cycle 370: post-stash inventory timeout retains recoverable work."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class PostStashInventoryTimeoutTests(unittest.TestCase):
    def test_inventory_timeout_retains_recovery_stash_and_retry_publishes_once(self):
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

            (relay / "baseline.txt").write_text(
                "baseline with unstaged work\n", encoding="utf-8"
            )
            (relay / "staged.txt").write_text(
                "receipt retry staged payload\n", encoding="utf-8"
            )
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text(
                "receipt retry untracked payload\n", encoding="utf-8"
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
                "correlation_id": "00000000-0000-4000-8000-000000000370",
                "status": "failed",
                "recorded_at": "2027-01-01T11:00:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            receipt_push_attempts = 0
            stash_list_attempts = 0

            def timeout_after_stash_inventory(args, *, timeout=60):
                nonlocal receipt_push_attempts, stash_list_attempts
                if len(args) > 3 and args[3] == "push":
                    receipt_push_attempts += 1
                    if receipt_push_attempts == 1:
                        raise RuntimeError("synthetic initial receipt push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "list":
                    stash_list_attempts += 1
                    result = original_run(args, timeout=timeout)
                    if stash_list_attempts == 2:
                        raise subprocess.TimeoutExpired(args, timeout)
                    return result
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=timeout_after_stash_inventory,
            ):
                with self.assertRaises(BridgeError):
                    consumer._publish_receipt(receipt)

            stash_entries = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(stash_entries), 3)
            self.assertEqual(stash_entries[1:], prior_stashes)
            recovery_stash = stash_entries[0]
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout, ""
            )
            self.assertEqual(
                git("rev-parse", "HEAD").stdout.strip(),
                git("show", "-s", "--format=%H", "HEAD").stdout.strip(),
            )
            local_receipt = git(
                "show", f"HEAD:activations/{receipt['event_id']}.json"
            )
            self.assertEqual(json.loads(local_receipt.stdout), receipt)
            self.assertEqual(
                git("ls-remote", "origin", "refs/heads/results-v2").stdout.split()[0],
                remote_before,
            )
            saved = git(
                "stash", "show", "-p", "--include-untracked", "stash@{0}"
            ).stdout
            self.assertIn("baseline with unstaged work", saved)
            self.assertIn("receipt retry staged payload", saved)
            self.assertIn("receipt retry untracked payload", saved)
            self.assertEqual(stash_list_attempts, 2)
            self.assertEqual(receipt_push_attempts, 1)

            # A clean retry publishes the already committed receipt without touching
            # the retained recovery stash. Restore it explicitly to prove no work loss.
            consumer._publish_receipt(receipt)
            git("fetch", "origin")
            published = git(
                "show", f"origin/results-v2:activations/{receipt['event_id']}.json"
            )
            self.assertEqual(json.loads(published.stdout), receipt)
            git("stash", "apply", "--index", recovery_stash)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                " M baseline.txt\nA  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "baseline.txt").read_text(encoding="utf-8"),
                "baseline with unstaged work\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "receipt retry staged payload\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "receipt retry untracked payload\n",
            )
            git("stash", "drop", "stash@{0}")
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.splitlines(),
                prior_stashes,
            )
            for index, (_, payload) in enumerate(reversed(prior_payloads)):
                saved_prior = git(
                    "stash", "show", "-p", "--include-untracked", f"stash@{{{index}}}"
                ).stdout
                self.assertIn(payload, saved_prior)


if __name__ == "__main__":
    unittest.main()
