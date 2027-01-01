"""Spiral cycles 357–358: cover final recovery push launch and rejection failures."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class FinalRecoveryPushFailureTests(unittest.TestCase):
    def test_final_recovery_push_failure_preserves_restored_work_and_retry_publishes_once(self):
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
            (relay / "tracked.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            baseline = git("rev-parse", "HEAD").stdout.strip()
            remote_baseline = git("rev-parse", "origin/results-v2").stdout.strip()

            (relay / "tracked.txt").write_text("valuable staged modification\n", encoding="utf-8")
            git("add", "tracked.txt")
            (relay / "untracked.txt").write_text("valuable untracked work\n", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1, "event_id": "e" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000357",
                "status": "failed", "recorded_at": "2027-01-01T07:40:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            pushes = 0
            applies = 0
            drops = 0

            def fail_final_recovery_push(args, *, timeout=60):
                nonlocal pushes, applies, drops
                if len(args) > 3 and args[3] == "push":
                    pushes += 1
                    if pushes == 1:
                        raise RuntimeError("synthetic initial push rejection")
                    if pushes == 2:
                        raise OSError("synthetic final recovery push launch failure")
                if len(args) > 4 and args[3] == "stash" and args[4] == "apply":
                    applies += 1
                if len(args) > 4 and args[3] == "stash" and args[4] == "drop":
                    drops += 1
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=fail_final_recovery_push):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_push_failed"):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            self.assertNotEqual(git("rev-parse", "HEAD").stdout.strip(), baseline)
            self.assertIn(receipt["event_id"], git("show", f"HEAD:{relative}").stdout)
            self.assertEqual(git("rev-parse", "origin/results-v2").stdout.strip(), remote_baseline)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "M  tracked.txt\n?? untracked.txt\n",
            )
            self.assertEqual(git("stash", "list", "--format=%H").stdout, "")
            self.assertEqual((applies, drops, pushes), (1, 1, 2))

            consumer._publish_receipt(receipt)
            git("fetch", "origin")
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), git("rev-parse", "origin/results-v2").stdout.strip())
            self.assertEqual(json.loads(git("show", f"origin/results-v2:{relative}").stdout), receipt)
            self.assertEqual((applies, drops), (1, 1))
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "M  tracked.txt\n?? untracked.txt\n",
            )

    def test_final_recovery_push_command_rejection_preserves_restored_work_and_retry_publishes_once(self):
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
            (relay / "tracked.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            baseline = git("rev-parse", "HEAD").stdout.strip()
            remote_baseline = git("rev-parse", "origin/results-v2").stdout.strip()

            (relay / "tracked.txt").write_text("valuable staged modification\n", encoding="utf-8")
            git("add", "tracked.txt")
            (relay / "untracked.txt").write_text("valuable untracked work\n", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1, "event_id": "f" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000358",
                "status": "failed", "recorded_at": "2027-01-01T07:50:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            pushes = 0
            applies = 0
            drops = 0

            def fail_final_recovery_push(args, *, timeout=60):
                nonlocal pushes, applies, drops
                if len(args) > 3 and args[3] == "push":
                    pushes += 1
                    if pushes == 1:
                        raise RuntimeError("synthetic initial push rejection")
                    if pushes == 2:
                        raise RuntimeError("synthetic final recovery push command rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "apply":
                    applies += 1
                if len(args) > 4 and args[3] == "stash" and args[4] == "drop":
                    drops += 1
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=fail_final_recovery_push):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_push_failed"):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            self.assertNotEqual(git("rev-parse", "HEAD").stdout.strip(), baseline)
            self.assertIn(receipt["event_id"], git("show", f"HEAD:{relative}").stdout)
            self.assertEqual(git("rev-parse", "origin/results-v2").stdout.strip(), remote_baseline)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "M  tracked.txt\n?? untracked.txt\n",
            )
            self.assertEqual(git("stash", "list", "--format=%H").stdout, "")
            self.assertEqual((applies, drops, pushes), (1, 1, 2))

            consumer._publish_receipt(receipt)
            git("fetch", "origin")
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), git("rev-parse", "origin/results-v2").stdout.strip())
            self.assertEqual(json.loads(git("show", f"origin/results-v2:{relative}").stdout), receipt)
            self.assertEqual((applies, drops), (1, 1))
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "M  tracked.txt\n?? untracked.txt\n",
            )


if __name__ == "__main__":
    unittest.main()
