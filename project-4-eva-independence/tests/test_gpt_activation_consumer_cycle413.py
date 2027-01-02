"""Spiral cycle 413: fail closed when stash reconciliation cannot be read."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import BridgeError, _restore_missing_stash_prefix


class StashReconciliationReadFailureTests(unittest.TestCase):
    def test_inventory_read_failure_after_ambiguous_store_stops_and_fails_closed(self):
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

            def complete_store_then_fail_reconciliation(args, *, timeout=60):
                nonlocal store_calls, inventory_reads
                if len(args) > 4 and args[3:5] == ["stash", "store"]:
                    store_calls += 1
                    original_run(args, timeout=timeout)
                    raise RuntimeError("synthetic wrapper error after store side effect")
                if len(args) > 4 and args[3:5] == ["stash", "list"]:
                    inventory_reads += 1
                    if inventory_reads > 1:
                        raise RuntimeError("synthetic stash inventory read failure")
                    return original_run(args, timeout=timeout)
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=complete_store_then_fail_reconciliation,
            ):
                with self.assertRaises(BridgeError) as caught:
                    _restore_missing_stash_prefix(relay, expected, missing)

            self.assertEqual(str(caught.exception), "activation_receipt_stash_failed")
            self.assertEqual(store_calls, 1)
            self.assertEqual(inventory_reads, 2)

            actual = []
            for line in git("stash", "list", "--format=%H%x09%gs").stdout.splitlines():
                sha, separator, subject = line.partition("\t")
                self.assertTrue(separator and sha and subject)
                actual.append((sha, subject))
            self.assertEqual(actual, expected[1:])


if __name__ == "__main__":
    unittest.main()
