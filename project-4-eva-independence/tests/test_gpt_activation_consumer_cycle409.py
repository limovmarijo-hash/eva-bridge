"""Spiral cycle 409: reconcile ambiguous git stash store outcomes."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import BridgeError, _restore_missing_stash_prefix


class AmbiguousStashStoreReconciliationTests(unittest.TestCase):
    def _repository_with_stashes(self, root: Path):
        relay = root / "relay"
        subprocess.run(["git", "init", str(relay)], check=True, capture_output=True, text=True)
        def git(*args):
            return subprocess.run(
                ["git", "-C", str(relay), *args],
                check=True, capture_output=True, text=True,
            )
        git("config", "user.name", "EVA test")
        git("config", "user.email", "eva-test@example.invalid")
        git("checkout", "-b", "test")
        (relay / "baseline.txt").write_text("baseline\\n", encoding="utf-8")
        git("add", "baseline.txt")
        git("commit", "-m", "baseline")
        for index in range(3):
            path = relay / f"prior-{index}.txt"
            path.write_text(f"stash payload {index}\\n", encoding="utf-8")
            git("add", path.name)
            git("stash", "push", "--include-untracked", "-m", f"prior stash {index}")
        expected = []
        for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
            sha, separator, subject = line.partition("\\t")
            self.assertTrue(separator and sha and subject)
            expected.append((sha, subject))
        self.assertEqual(len(expected), 3)
        git("stash", "drop", "stash@{0}")
        return relay, git, expected

    def test_completed_store_then_runtime_error_is_reconciled(self):
        with tempfile.TemporaryDirectory() as temp:
            relay, git, expected = self._repository_with_stashes(Path(temp))
            missing = [expected[0]]
            original_run = gpt_activation_consumer._run
            store_calls = 0

            def complete_then_error(args, *, timeout=60):
                nonlocal store_calls
                if len(args) > 4 and args[3:5] == ["stash", "store"]:
                    store_calls += 1
                    original_run(args, timeout=timeout)
                    raise RuntimeError("synthetic wrapper error after completed store")
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=complete_then_error):
                verified = _restore_missing_stash_prefix(relay, expected, missing)

            self.assertFalse(verified)
            self.assertEqual(store_calls, 1)
            actual = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\\t")
                self.assertTrue(separator and sha and subject)
                actual.append((sha, subject))
            self.assertEqual(actual, expected)

    def test_rejected_store_fails_closed_without_claiming_repair(self):
        with tempfile.TemporaryDirectory() as temp:
            relay, git, expected = self._repository_with_stashes(Path(temp))
            missing = [expected[0]]
            original_run = gpt_activation_consumer._run

            def reject_before_side_effect(args, *, timeout=60):
                if len(args) > 4 and args[3:5] == ["stash", "store"]:
                    raise RuntimeError("synthetic rejection before store side effect")
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=reject_before_side_effect):
                with self.assertRaises(BridgeError) as caught:
                    _restore_missing_stash_prefix(relay, expected, missing)

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            actual = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(actual, [record[0] for record in expected[1:]])


if __name__ == "__main__":
    unittest.main()
