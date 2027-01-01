"""Spiral cycle 326: recover after receipt verification completes ambiguously."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class ReceiptVerificationTimeoutRecoveryTests(unittest.TestCase):
    def test_completed_commit_verification_timeout_retries_same_receipt_commit(self):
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

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "d" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000033",
                "status": "failed",
                "recorded_at": "2027-01-01T02:00:00+00:00",
            }
            relative = f"activations/{receipt['event_id']}.json"
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_remote = git("rev-parse", "origin/results-v2").stdout.strip()
            pushes = []
            original_helper = gpt_activation_consumer._run

            def track_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_helper(args, timeout=timeout)

            def complete_then_timeout(args, **kwargs):
                result = real_run(args, **kwargs)
                command = list(args)
                if (
                    len(command) > 4
                    and command[0] == "git"
                    and command[3] == "show"
                    and command[4] == f"HEAD:{relative}"
                ):
                    raise subprocess.TimeoutExpired(command, kwargs.get("timeout", 20))
                return result

            with patch("gpt_activation_consumer._run", side_effect=track_push):
                with patch(
                    "gpt_activation_consumer.subprocess.run",
                    side_effect=complete_then_timeout,
                ):
                    with self.assertRaisesRegex(
                        gpt_activation_consumer.BridgeError,
                        "activation_receipt_commit_failed",
                    ):
                        consumer._publish_receipt(receipt)

            self.assertEqual(pushes, [])
            self.assertNotEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(), before_remote
            )
            local_bytes = git("show", f"HEAD:{relative}").stdout.encode("utf-8")
            self.assertEqual(
                json.loads(local_bytes.decode("utf-8"))["event_id"],
                receipt["event_id"],
            )
            self.assertEqual(git("rev-list", "--count", "HEAD").stdout.strip(), "2")

            retry_pushes = []

            def count_retry_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_helper(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run", side_effect=count_retry_push
            ):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            self.assertEqual(len(retry_pushes), 1)
            self.assertEqual(git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2")
            self.assertEqual(
                json.loads(git("show", f"origin/results-v2:{relative}").stdout)["event_id"],
                receipt["event_id"],
            )
            self.assertEqual(
                git("rev-parse", "HEAD").stdout.strip(),
                git("rev-parse", "origin/results-v2").stdout.strip(),
            )


if __name__ == "__main__":
    unittest.main()
