"""Spiral cycle 360: normalize recovery prior-stash inventory rejection."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class PriorStashInventoryCommandRejectionTests(unittest.TestCase):
    def test_prior_stash_inventory_rejection_preserves_work_and_retry_publishes_once(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "init", str(relay)], check=True, capture_output=True, text=True)

            def git(*args):
                return subprocess.run(["git", "-C", str(relay), *args], check=True, capture_output=True, text=True)

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "tracked.txt").write_text("baseline\\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            baseline = git("rev-parse", "HEAD").stdout.strip()
            remote_baseline = git("rev-parse", "origin/results-v2").stdout.strip()

            (relay / "tracked.txt").write_text("valuable staged modification\\n", encoding="utf-8")
            git("add", "tracked.txt")
            (relay / "untracked.txt").write_text("valuable untracked work\\n", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1, "event_id": "a" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000360",
                "status": "failed", "recorded_at": "2027-01-01T08:35:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            pushes = 0
            stash_list_calls = 0
            stash_push_calls = 0

            def reject_prior_stash_inventory(args, *, timeout=60):
                nonlocal pushes, stash_list_calls, stash_push_calls
                if len(args) > 3 and args[3] == "push":
                    pushes += 1
                    if pushes == 1:
                        raise RuntimeError("synthetic initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "list":
                    stash_list_calls += 1
                    if stash_list_calls == 1:
                        raise RuntimeError("synthetic prior-stash inventory command rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    stash_push_calls += 1
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=reject_prior_stash_inventory):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_stash_failed"):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            self.assertNotEqual(git("rev-parse", "HEAD").stdout.strip(), baseline)
            self.assertEqual(git("rev-parse", "origin/results-v2").stdout.strip(), remote_baseline)
            self.assertIn(receipt["event_id"], git("show", f"HEAD:{relative}").stdout)
            self.assertEqual(pushes, 1)
            self.assertEqual(stash_list_calls, 1)
            self.assertEqual(stash_push_calls, 0)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, "")
            expected_work = "M  tracked.txt\\n?? untracked.txt\\n"
            self.assertEqual(git("status", "--porcelain", "--untracked-files=all").stdout, expected_work)

            retry_pushes = []
            retry_stash_operations = []

            def count_retry(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                if len(args) > 3 and args[3] == "stash":
                    retry_stash_operations.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=count_retry):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            self.assertEqual(len(retry_pushes), 1)
            self.assertEqual(retry_stash_operations, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), git("rev-parse", "origin/results-v2").stdout.strip())
            self.assertEqual(json.loads(git("show", f"origin/results-v2:{relative}").stdout), receipt)
            self.assertEqual(git("status", "--porcelain", "--untracked-files=all").stdout, expected_work)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, "")


if __name__ == "__main__":
    unittest.main()
