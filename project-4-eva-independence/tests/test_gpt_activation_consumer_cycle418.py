"""Spiral cycle 418: stop safely when another writer drops a stash mid-repair."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import BridgeError, _restore_missing_stash_prefix


class ConcurrentStashDropBetweenRestoresTests(unittest.TestCase):
    def test_concurrent_stash_drop_between_verified_prefix_restores_fails_closed(self):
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
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            for index in range(3):
                path = relay / f"prior-{index}.txt"
                path.write_text(f"stash payload {index}\n", encoding="utf-8")
                git("add", path.name)
                git("stash", "push", "--include-untracked", "-m", f"prior stash {index}")

            expected = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\t")
                self.assertTrue(separator and sha and subject)
                expected.append((sha, subject))
            self.assertEqual(len(expected), 3)

            git("stash", "drop", "stash@{0}")
            git("stash", "drop", "stash@{0}")
            missing = expected[:2]
            original_run = gpt_activation_consumer._run
            store_calls = 0
            inventory_reads = 0
            concurrently_dropped = None

            def interleave_concurrent_drop(args, *, timeout=60):
                nonlocal store_calls, inventory_reads, concurrently_dropped
                if len(args) > 4 and args[3:5] == ["stash", "store"]:
                    store_calls += 1
                    if store_calls == 2:
                        # The first restored prefix entry has already been
                        # independently verified. Simulate another local Git
                        # writer dropping the remaining older stash before the
                        # next store. The helper must detect the changed full
                        # inventory after its second store and stop.
                        git("stash", "drop", "stash@{1}")
                        concurrently_dropped = expected[2]
                if len(args) > 4 and args[3:5] == ["stash", "list"]:
                    inventory_reads += 1
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=interleave_concurrent_drop,
            ):
                with self.assertRaises(BridgeError) as caught:
                    _restore_missing_stash_prefix(relay, expected, missing)

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            self.assertEqual(store_calls, 2)
            self.assertEqual(inventory_reads, 3)
            self.assertEqual(concurrently_dropped, expected[2])

            actual = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\t")
                self.assertTrue(separator and sha and subject)
                actual.append((sha, subject))
            self.assertEqual(actual, [expected[0], expected[1]])

            # The concurrent writer removed the stash reference, but the
            # underlying commit remains available; this helper did not prune it.
            git("cat-file", "-e", f"{expected[2][0]}^{{commit}}")
            self.assertEqual(
                git("show", "stash@{0}:prior-2.txt").stdout,
                "stash payload 2\n",
            )
            self.assertEqual(
                git("show", "stash@{1}:prior-1.txt").stdout,
                "stash payload 1\n",
            )


if __name__ == "__main__":
    unittest.main()
