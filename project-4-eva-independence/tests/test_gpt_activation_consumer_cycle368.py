"""Spiral cycle 368: ambiguous recovery stash push preserves pre-existing stashes."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class AmbiguousRecoveryStashWithPreexistingEntriesTests(unittest.TestCase):
    def test_late_stash_push_failure_restores_new_work_and_preserves_prior_stashes(self):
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
                "event_id": "8" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000368",
                "status": "failed",
                "recorded_at": "2027-01-01T10:45:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            receipt_push_attempts = 0
            recovery_stash_attempts = 0

            def report_late_stash_push_failure(args, *, timeout=60):
                nonlocal receipt_push_attempts, recovery_stash_attempts
                if len(args) > 3 and args[3] == "push":
                    receipt_push_attempts += 1
                    if receipt_push_attempts == 1:
                        raise RuntimeError("synthetic initial receipt push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    recovery_stash_attempts += 1
                    result = original_run(args, timeout=timeout)
                    if recovery_stash_attempts == 1:
                        raise RuntimeError("synthetic wrapper failure after successful stash push")
                    return result
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=report_late_stash_push_failure,
            ):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            self.assertEqual(
                git("rev-parse", "HEAD").stdout.strip(),
                git("rev-parse", "origin/results-v2").stdout.strip(),
            )
            published = git(
                "show", f"origin/results-v2:activations/{receipt['event_id']}.json"
            )
            self.assertEqual(json.loads(published.stdout), receipt)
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
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.splitlines(),
                prior_stashes,
            )
            for index, (_, payload) in enumerate(reversed(prior_payloads)):
                saved = git(
                    "stash", "show", "-p", "--include-untracked", f"stash@{{{index}}}"
                ).stdout
                self.assertIn(payload, saved)
            self.assertEqual(receipt_push_attempts, 2)
            self.assertEqual(recovery_stash_attempts, 1)


if __name__ == "__main__":
    unittest.main()
