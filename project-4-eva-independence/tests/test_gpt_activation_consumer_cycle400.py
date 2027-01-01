"""Spiral cycle 400: preserve a concurrent stash created immediately before EVA's recovery stash."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class IndependentStashInventoryTests(unittest.TestCase):
    def test_stash_created_after_inventory_but_before_recovery_push_is_preserved(self):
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

            (relay / "baseline.txt").write_text("baseline with unstaged work\n", encoding="utf-8")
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
            receipt = {
                "schema_version": 1,
                "event_id": "a" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000400",
                "status": "failed",
                "recorded_at": "2027-01-01T19:00:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = 0
            injected_independent_stash = False
            independent_stash_sha = None

            def inject_independent_stash(args, *, timeout=60):
                nonlocal push_attempts, injected_independent_stash, independent_stash_sha
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("synthetic initial receipt push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    if not injected_independent_stash:
                        # Inject a separate writer after EVA's pre-operation inventory
                        # but immediately before EVA creates its own recovery stash.
                        (relay / "independent.txt").write_text(
                            "independent concurrent stash payload\n", encoding="utf-8"
                        )
                        git("add", "independent.txt")
                        git("stash", "push", "-m", "independent concurrent stash", "--", "independent.txt")
                        independent_stash_sha = git("stash", "list", "--format=%H").stdout.splitlines()[0]
                        injected_independent_stash = True
                    return original_run(args, timeout=timeout)
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=inject_independent_stash):
                consumer._publish_receipt(receipt)

            self.assertTrue(injected_independent_stash)
            self.assertEqual(push_attempts, 2)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                original_status,
            )
            self.assertEqual(
                (relay / "baseline.txt").read_text(encoding="utf-8"),
                "baseline with unstaged work\n",
            )
            self.assertEqual((relay / "staged.txt").read_text(encoding="utf-8"), "staged payload\n")
            self.assertEqual((relay / "untracked.txt").read_text(encoding="utf-8"), "untracked payload\n")

            remaining_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(remaining_stashes, [independent_stash_sha, *prior_stashes])
            independent_patch = git(
                "stash", "show", "-p", "--include-untracked", independent_stash_sha
            ).stdout
            self.assertIn("independent concurrent stash payload", independent_patch)

            git("fetch", "origin")
            relative = f"activations/{receipt['event_id']}.json"
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout), receipt)


if __name__ == "__main__":
    unittest.main()
