"""Spiral cycle 415: reject a successful but side-effect-free stash store."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import BridgeError, _restore_missing_stash_prefix


class SilentStashStoreNoOpTests(unittest.TestCase):
    def test_successful_store_without_side_effect_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            relay = Path(temp) / "relay"
            subprocess.run(
                ["git", "init", str(relay)], check=True, capture_output=True, text=True
            )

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
            for index in range(2):
                path = relay / f"prior-{index}.txt"
                path.write_text(f"stash payload {index}\\n", encoding="utf-8")
                git("add", path.name)
                git("stash", "push", "--include-untracked", "-m", f"prior stash {index}")

            expected = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\\t")
                self.assertTrue(separator and sha and subject)
                expected.append((sha, subject))
            self.assertEqual(len(expected), 2)

            git("stash", "drop", "stash@{0}")
            missing = expected[:1]
            store_calls = 0
            inventory_reads = 0

            def successful_no_op(args, *, timeout=60):
                nonlocal store_calls, inventory_reads
                if len(args) > 4 and args[3:5] == ["stash", "store"]:
                    store_calls += 1
                    return None
                if len(args) > 4 and args[3:5] == ["stash", "list"]:
                    inventory_reads += 1
                return gpt_activation_consumer._run_original_for_cycle415(
                    args, timeout=timeout
                )

            original_run = gpt_activation_consumer._run
            gpt_activation_consumer._run_original_for_cycle415 = original_run
            try:
                with patch(
                    "gpt_activation_consumer._run",
                    side_effect=successful_no_op,
                ):
                    with self.assertRaises(BridgeError) as caught:
                        _restore_missing_stash_prefix(relay, expected, missing)
            finally:
                del gpt_activation_consumer._run_original_for_cycle415

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            self.assertEqual(store_calls, 1)
            self.assertEqual(inventory_reads, 1)

            actual = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\\t")
                self.assertTrue(separator and sha and subject)
                actual.append((sha, subject))
            self.assertEqual(actual, expected[1:])


if __name__ == "__main__":
    unittest.main()
