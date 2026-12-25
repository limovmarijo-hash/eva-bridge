import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, call

from gpt_activation_consumer import ActivationConsumer


class ReceiptPublicationTests(unittest.TestCase):
    def test_local_unpublished_receipt_is_not_mistaken_for_remote_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay,
                state_file=root / "state.json",
                prompt_file=root / "prompt.txt",
                activation_script=script,
            )
            event_id = "a" * 32
            relative = f"activations/{event_id}.json"
            local_receipt = relay / relative
            local_receipt.parent.mkdir()
            local_receipt.write_text("stale local receipt", encoding="utf-8")
            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000001",
                "status": "failed",
                "recorded_at": "2026-12-25T00:00:00+00:00",
            }

            def fake_run(args, **kwargs):
                self.assertEqual(args[4], "ls-tree")
                self.assertEqual(args[7], "origin/results")
                self.assertEqual(args[-1], relative)
                class Result:
                    returncode = 0
                    stdout = ""
                return Result()

            with patch("gpt_activation_consumer.subprocess.run", side_effect=fake_run) as run, \
                 patch("gpt_activation_consumer._run") as git_run:
                consumer._publish_receipt(receipt)

            run.assert_called_once()
            self.assertEqual(local_receipt.read_text(encoding="utf-8").count("stale"), 0)
            self.assertIn(call(["git", "-C", str(relay), "push", "origin", "HEAD:results"]), git_run.call_args_list)


if __name__ == "__main__":
    unittest.main()
