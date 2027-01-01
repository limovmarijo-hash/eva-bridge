"""Spiral cycle 399: fail closed when recovery-stash identity is ambiguous."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer, BridgeError


class DuplicateRecoveryStashIdentityTests(unittest.TestCase):
    def test_duplicate_event_scoped_stashes_are_preserved_and_fail_closed(self):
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
            event_id = "9" * 32
            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000399",
                "status": "failed",
                "recorded_at": "2027-01-01T18:20:00+00:00",
            }
            marker = f"EVA receipt retry {event_id}"
            original_run = gpt_activation_consumer._run
            push_attempts = 0
            recovery_stash_sha = None
            duplicate_stash_sha = None

            def inject_duplicate_matching_stash(args, *, timeout=60):
                nonlocal push_attempts, recovery_stash_sha, duplicate_stash_sha
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("synthetic initial receipt push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    result = original_run(args, timeout=timeout)
                    if recovery_stash_sha is None:
                        recovery_stash_sha = git("stash", "list", "--format=%H").stdout.splitlines()[0]
                        (relay / "concurrent.txt").write_text(
                            "concurrent duplicate-marker payload\n", encoding="utf-8"
                        )
                        git("add", "concurrent.txt")
                        git("stash", "push", "--include-untracked", "-m", marker)
                        duplicate_stash_sha = git("stash", "list", "--format=%H").stdout.splitlines()[0]
                    return result
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=inject_duplicate_matching_stash):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            self.assertEqual(push_attempts, 1)
            self.assertIsNotNone(recovery_stash_sha)
            self.assertIsNotNone(duplicate_stash_sha)
            self.assertNotEqual(recovery_stash_sha, duplicate_stash_sha)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "",
            )

            entries = git("stash", "list", "--format=%H%x09%gs").stdout.splitlines()
            matching = [
                line.split("\t", 1)[0]
                for line in entries
                if line.endswith(marker)
            ]
            self.assertEqual(set(matching), {recovery_stash_sha, duplicate_stash_sha})
            remaining = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(
                set(remaining),
                {recovery_stash_sha, duplicate_stash_sha, *prior_stashes},
            )
            self.assertEqual(len(remaining), 4)

            recovery_patch = git(
                "stash", "show", "-p", "--include-untracked", recovery_stash_sha
            ).stdout
            for marker_text in (
                "baseline with unstaged work",
                "staged payload",
                "untracked payload",
            ):
                self.assertIn(marker_text, recovery_patch)
            duplicate_patch = git(
                "stash", "show", "-p", "--include-untracked", duplicate_stash_sha
            ).stdout
            self.assertIn("concurrent duplicate-marker payload", duplicate_patch)

            local_receipt = git("show", f"HEAD:activations/{event_id}.json")
            self.assertEqual(json.loads(local_receipt.stdout), receipt)
            self.assertEqual(
                git("ls-remote", "origin", "refs/heads/results-v2").stdout.strip(),
                remote_before,
            )


if __name__ == "__main__":
    unittest.main()
