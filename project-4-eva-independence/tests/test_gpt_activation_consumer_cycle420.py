"""Spiral cycle 420: detect a stash change between preflight and first store."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import BridgeError, _restore_missing_stash_prefix


class ConcurrentStashBeforeFirstStoreTests(unittest.TestCase):
    def test_concurrent_stash_insert_after_preflight_stops_after_one_store(self):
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

            # Leave only the oldest original stash, making the two newer
            # entries the missing prefix that recovery would restore.
            git("stash", "drop", "stash@{0}")
            git("stash", "drop", "stash@{0}")
            original_run = gpt_activation_consumer._run
            store_calls = 0
            inventory_reads = 0
            concurrent_record = None

            def interleave_after_preflight(args, *, timeout=60):
                nonlocal store_calls, inventory_reads, concurrent_record
                if len(args) > 4 and args[3:5] == ["stash", "list"]:
                    inventory_reads += 1
                if len(args) > 4 and args[3:5] == ["stash", "store"]:
                    store_calls += 1
                    if store_calls == 1:
                        # The preflight has already observed the expected
                        # suffix. An independent writer now inserts a stash
                        # immediately before the first recovery mutation.
                        (relay / "concurrent.txt").write_text(
                            "concurrent writer payload\\n", encoding="utf-8"
                        )
                        git("add", "concurrent.txt")
                        git(
                            "stash", "push", "--include-untracked",
                            "-m", "concurrent writer stash",
                        )
                        line = git(
                            "stash", "list", "--format=%H%x09%gs"
                        ).stdout.splitlines()[0]
                        sha, separator, subject = line.partition("\\t")
                        self.assertTrue(separator and sha and subject)
                        concurrent_record = (sha, subject)
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=interleave_after_preflight,
            ):
                with self.assertRaises(BridgeError) as caught:
                    _restore_missing_stash_prefix(relay, expected, expected[:2])

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            # One store may already have happened in this unavoidable race
            # window, but the post-store inventory check must stop the prefix.
            self.assertEqual(store_calls, 1)
            self.assertEqual(inventory_reads, 2)
            self.assertIsNotNone(concurrent_record)

            actual = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\\t")
                self.assertTrue(separator and sha and subject)
                actual.append((sha, subject))
            self.assertEqual(actual, [expected[1], concurrent_record, expected[2]])

            # The concurrent writer's payload, the first restored prefix
            # entry, and the original surviving stash all remain recoverable.
            self.assertEqual(
                git("show", "stash@{0}:prior-1.txt").stdout,
                "stash payload 1\\n",
            )
            self.assertEqual(
                git("show", "stash@{1}:concurrent.txt").stdout,
                "concurrent writer payload\\n",
            )
            self.assertEqual(
                git("show", "stash@{2}:prior-0.txt").stdout,
                "stash payload 0\\n",
            )
            git("cat-file", "-e", f"{expected[0][0]}^{{commit}}")


if __name__ == "__main__":
    unittest.main()
