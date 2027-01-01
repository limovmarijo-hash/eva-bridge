"""Spiral cycle 333: normalize receipt read failures on the no-op staging path."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class NoOpStageReceiptReadFailureTests(unittest.TestCase):
    def test_receipt_read_error_on_noop_stage_blocks_push_and_retry_publishes_once(self):
        real_run = subprocess.run
        real_read_bytes = Path.read_bytes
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

            event_id = "8" * 32
            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000046",
                "status": "failed",
                "recorded_at": "2027-01-01T03:25:00+00:00",
            }
            relative = f"activations/{event_id}.json"
            target = relay / relative
            # Model a previously completed local receipt commit whose push has
            # not yet happened. _publish_receipt must verify it before retrying.
            gpt_activation_consumer._atomic_json(target, receipt)
            git("add", "--", relative)
            git("commit", "--only", "-m", "pre-existing local receipt", "--", relative)
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_remote = git("rev-parse", "origin/results-v2").stdout.strip()
            self.assertNotEqual(before_head, before_remote)

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            read_failures = []
            pushes = []
            original_helper = gpt_activation_consumer._run

            def fail_target_read_once(path):
                if path.resolve() == target.resolve() and not read_failures:
                    read_failures.append(path)
                    raise PermissionError("synthetic no-op receipt read denial")
                return real_read_bytes(path)

            def track_push(args, *, timeout=60):
                command = list(args)
                if len(command) > 3 and command[3] == "push":
                    pushes.append(command)
                return original_helper(args, timeout=timeout)

            with patch.object(Path, "read_bytes", new=fail_target_read_once):
                with patch("gpt_activation_consumer._run", side_effect=track_push):
                    with self.assertRaisesRegex(
                        gpt_activation_consumer.BridgeError,
                        "activation_receipt_stage_failed",
                    ):
                        consumer._publish_receipt(receipt)

            self.assertEqual(len(read_failures), 1)
            self.assertEqual(pushes, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(), before_remote
            )
            self.assertEqual(git("status", "--porcelain").stdout.strip(), "")
            self.assertEqual(
                git("show", f"HEAD:{relative}").stdout.encode("utf-8"),
                target.read_bytes(),
            )

            retry_pushes = []

            def track_retry_push(args, *, timeout=60):
                command = list(args)
                if len(command) > 3 and command[3] == "push":
                    retry_pushes.append(command)
                return original_helper(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=track_retry_push):
                consumer._publish_receipt(receipt)

            self.assertEqual(len(retry_pushes), 1)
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
