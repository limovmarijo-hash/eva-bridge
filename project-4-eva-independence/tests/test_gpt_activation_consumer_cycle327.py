"""Spiral cycle 327: reject stale receipt bytes already present in HEAD."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class ReceiptHeadContentMismatchTests(unittest.TestCase):
    def test_noop_stage_with_stale_head_receipt_fails_before_push(self):
        real_run = subprocess.run
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            real_run(["git", "init", "--bare", str(remote)], check=True,
                     capture_output=True, text=True)
            real_run(["git", "init", str(relay)], check=True,
                     capture_output=True, text=True)

            def git(*args):
                return real_run(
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
            git("fetch", "origin")

            event_id = "e" * 32
            relative = f"activations/{event_id}.json"
            target = relay / relative
            target.parent.mkdir(parents=True)
            stale_receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000041",
                "status": "failed",
                "recorded_at": "2027-01-01T01:00:00+00:00",
            }
            target.write_text(json.dumps(stale_receipt, sort_keys=True) + "\n",
                              encoding="utf-8")
            git("add", "--", relative)
            git("commit", "-m", "local stale receipt not yet published")
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_remote = git("rev-parse", "origin/results-v2").stdout.strip()
            stale_head_bytes = git("show", f"HEAD:{relative}").stdout.encode("utf-8")

            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000041",
                "status": "failed",
                "recorded_at": "2027-01-01T02:00:00+00:00",
            }
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            original_helper = gpt_activation_consumer._run
            pushes = []

            def successful_noop_add(args, *, timeout=60):
                if len(args) > 3 and args[3] == "add":
                    return ""
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_helper(args, timeout=timeout)

            with patch("gpt_activation_consumer._run",
                       side_effect=successful_noop_add):
                with self.assertRaisesRegex(
                    gpt_activation_consumer.BridgeError,
                    "activation_receipt_stage_failed",
                ):
                    consumer._publish_receipt(receipt)

            self.assertEqual(pushes, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(),
                before_remote,
            )
            self.assertEqual(git("show", f"HEAD:{relative}").stdout.encode("utf-8"),
                             stale_head_bytes)
            self.assertNotEqual(target.read_bytes(), stale_head_bytes)
            self.assertEqual(
                json.loads(target.read_text(encoding="utf-8"))["recorded_at"],
                receipt["recorded_at"],
            )


if __name__ == "__main__":
    unittest.main()
