"""Spiral cycle 421: detect a stash insertion between prefix restores."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from gpt_activation_consumer import BridgeError, _restore_missing_stash_prefix


class ConcurrentStashBetweenRestoresTests(unittest.TestCase):
    def test_concurrent_stash_insert_before_second_store_stops_after_detection(self):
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

            store_calls = 0
            inventory_reads = 0
            concurrent_record = None

            def interleave_before_second_store(args, *, timeout=60):
                nonlocal store_calls, inventory_reads, concurrent_record
                if len(args) > 4 and args[3:5] == ["stash", "list"]:
                    inventory_reads += 1
                if len(args) > 4 and args[3:5] == ["stash", "store"]:
                    store_calls += 1
                    if store_calls == 2:
                        # The first restored entry has already passed its
                        # full-inventory verification. An independent writer
                        # inserts a stash immediately before the next store.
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
                return subprocess.run(
                    args, text=True, encoding="utf-8", errors="replace",
                    capture_output=True, timeout=timeout, check=False,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                ).stdout.strip() if False else _original_run(args, timeout=timeout)

            from gpt_activation_consumer import _run as _original_run
            with patch(
                "gpt_activation_consumer._run",
                side_effect=interleave_before_second_store,
            ):
                with self.assertRaises(BridgeError) as caught:
                    _restore_missing_stash_prefix(relay, expected, expected[:2])

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            self.assertEqual(store_calls, 2)
            self.assertEqual(inventory_reads, 3)
            self.assertIsNotNone(concurrent_record)

            actual = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\\t")
                self.assertTrue(separator and sha and subject)
                actual.append((sha, subject))
            self.assertEqual(
                actual, [expected[0], concurrent_record, expected[1], expected[2]]
            )

            self.assertEqual(
                git("show", "stash@{0}:prior-2.txt").stdout,
                "stash payload 2\\n",
            )
            self.assertEqual(
                git("show", "stash@{1}:concurrent.txt").stdout,
                "concurrent writer payload\\n",
            )
            self.assertEqual(
                git("show", "stash@{2}:prior-1.txt").stdout,
                "stash payload 1\\n",
            )
            self.assertEqual(
                git("show", "stash@{3}:prior-0.txt").stdout,
                "stash payload 0\\n",
            )
            git("cat-file", "-e", f"{expected[0][0]}^{{commit}}")


if __name__ == "__main__":
    unittest.main()
