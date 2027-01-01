"""Spiral cycle 325: verify receipt commit contents before publishing."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gpt_activation_consumer
from gpt_activation_consumer import ActivationConsumer


class ReceiptCommitEvidenceTests(unittest.TestCase):
    def test_successful_noop_commit_fails_closed_and_retry_publishes_once(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(["git", "init", "--bare", str(remote)], check=True,
                           capture_output=True, text=True)
            subprocess.run(["git", "init", str(relay)], check=True,
                           capture_output=True, text=True)

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            baseline = relay / "baseline.txt"
            baseline.write_text("baseline\\n", encoding="utf-8")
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
                "event_id": "c" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000032",
                "status": "failed",
                "recorded_at": "2027-01-01T01:45:00+00:00",
            }
            relative = f"activations/{receipt['event_id']}.json"
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_remote = git("rev-parse", "origin/results-v2").stdout.strip()
            original_run = gpt_activation_consumer._run
            pushes = []

            def report_commit_success_without_commit(args, *, timeout=60):
                if len(args) > 3 and args[3] == "commit":
                    return ""
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=report_commit_success_without_commit,
            ):
                with self.assertRaisesRegex(
                    gpt_activation_consumer.BridgeError,
                    "activation_receipt_commit_failed",
                ):
                    consumer._publish_receipt(receipt)

            self.assertEqual(pushes, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(), before_remote
            )
            self.assertEqual(
                git("diff", "--cached", "--name-only").stdout.splitlines(),
                [relative],
            )

            retry_pushes = []

            def count_retry_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run", side_effect=count_retry_push
            ):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            self.assertEqual(len(retry_pushes), 1)
            published = json.loads(git("show", f"origin/results-v2:{relative}").stdout)
            self.assertEqual(published["event_id"], receipt["event_id"])
            self.assertEqual(
                git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2"
            )


if __name__ == "__main__":
    unittest.main()
