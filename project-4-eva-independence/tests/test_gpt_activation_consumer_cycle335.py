"""Spiral cycle 335: normalize remote receipt lookup launch and timeout failures."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class ReceiptLookupFailureTests(unittest.TestCase):
    def test_lookup_timeout_and_launch_error_block_then_retry_once(self):
        real_run = subprocess.run
        failures = (
            "timeout",
            "launch_error",
        )
        for failure in failures:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as temp:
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
                (relay / "baseline.txt").write_text("baseline\\n", encoding="utf-8")
                git("add", "baseline.txt")
                git("commit", "-m", "baseline")
                git("push", "-u", "origin", "results-v2")
                git("fetch", "origin")

                event_id = "e" * 32
                receipt = {
                    "schema_version": 1,
                    "event_id": event_id,
                    "correlation_id": "00000000-0000-4000-8000-000000000043",
                    "status": "failed",
                    "recorded_at": "2027-01-01T03:00:00+00:00",
                }
                relative = f"activations/{event_id}.json"
                target = relay / relative
                before_head = git("rev-parse", "HEAD").stdout.strip()
                before_remote = git("rev-parse", "origin/results-v2").stdout.strip()
                consumer = ActivationConsumer(
                    relay_repo=relay, state_file=root / "state.json",
                    prompt_file=root / "prompt.txt", activation_script=script,
                    result_branch="results-v2",
                )
                original_helper = gpt_activation_consumer._run
                pushes = []
                failed = False

                def fail_lookup_once(args, **kwargs):
                    nonlocal failed
                    command = list(args)
                    if (
                        not failed
                        and len(command) > 4
                        and command[0] == "git"
                        and command[3] == "ls-tree"
                        and command[4] == "-r"
                    ):
                        failed = True
                        if failure == "timeout":
                            raise subprocess.TimeoutExpired(command, timeout=20)
                        raise OSError("synthetic git launch failure")
                    return real_run(args, **kwargs)

                def track_push(args, *, timeout=60):
                    command = list(args)
                    if len(command) > 3 and command[3] == "push":
                        pushes.append(command)
                    return original_helper(args, timeout=timeout)

                with patch("gpt_activation_consumer.subprocess.run", side_effect=fail_lookup_once):
                    with patch("gpt_activation_consumer._run", side_effect=track_push):
                        with self.assertRaisesRegex(
                            gpt_activation_consumer.BridgeError,
                            "activation_receipt_lookup_failed",
                        ):
                            consumer._publish_receipt(receipt)

                self.assertTrue(failed)
                self.assertEqual(pushes, [])
                self.assertFalse(target.exists())
                self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
                self.assertEqual(
                    git("rev-parse", "origin/results-v2").stdout.strip(), before_remote
                )

                with patch("gpt_activation_consumer._run", side_effect=track_push):
                    consumer._publish_receipt(receipt)

                git("fetch", "origin")
                self.assertEqual(len(pushes), 1)
                self.assertEqual(git("rev-list", "--count", "HEAD").stdout.strip(), "2")
                self.assertEqual(
                    git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2"
                )
                self.assertEqual(
                    git("show", f"origin/results-v2:{relative}").stdout.encode("utf-8"),
                    target.read_bytes(),
                )
                self.assertEqual(
                    git("rev-parse", "HEAD").stdout.strip(),
                    git("rev-parse", "origin/results-v2").stdout.strip(),
                )


if __name__ == "__main__":
    unittest.main()
