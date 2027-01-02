"""Spiral cycle 419: preflight stash inventory before the first restore."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import BridgeError, _restore_missing_stash_prefix


class StashInventoryPreflightTests(unittest.TestCase):
    def test_concurrent_stash_insert_before_first_restore_fails_without_mutation(self):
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
            git("stash", "drop", "stash@{0}")

            # An independent writer changes the inventory after the caller's
            # snapshot but before recovery starts.
            (relay / "concurrent.txt").write_text(
                "concurrent writer payload\\n", encoding="utf-8"
            )
            git("add", "concurrent.txt")
            git("stash", "push", "--include-untracked", "-m", "concurrent writer stash")
            actual_before = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\\t")
                self.assertTrue(separator and sha and subject)
                actual_before.append((sha, subject))
            self.assertEqual(len(actual_before), 2)
            self.assertEqual(actual_before[1], expected[2])

            original_run = gpt_activation_consumer._run
            store_calls = 0
            inventory_reads = 0

            def observe_commands(args, *, timeout=60):
                nonlocal store_calls, inventory_reads
                if len(args) > 4 and args[3:5] == ["stash", "store"]:
                    store_calls += 1
                if len(args) > 4 and args[3:5] == ["stash", "list"]:
                    inventory_reads += 1
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=observe_commands,
            ):
                with self.assertRaises(BridgeError) as caught:
                    _restore_missing_stash_prefix(relay, expected, expected[:2])

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            self.assertEqual(store_calls, 0)
            self.assertEqual(inventory_reads, 1)

            actual_after = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\\t")
                self.assertTrue(separator and sha and subject)
                actual_after.append((sha, subject))
            self.assertEqual(actual_after, actual_before)
            self.assertEqual(
                git("show", "stash@{0}:concurrent.txt").stdout,
                "concurrent writer payload\\n",
            )
            self.assertEqual(
                git("show", "stash@{1}:prior-2.txt").stdout,
                "stash payload 2\\n",
            )
            git("cat-file", "-e", f"{expected[1][0]}^{{commit}}")


if __name__ == "__main__":
    unittest.main()
