"""Spiral cycle 343: normalize receipt publication refresh failures."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class ReceiptPublicationRefreshFailureTests(unittest.TestCase):
    def _consumer(self, root):
        relay = root / "relay"
        relay.mkdir()
        (relay / ".git").mkdir()
        script = root / "activate.ps1"
        script.write_text("# test double", encoding="utf-8")
        return ActivationConsumer(
            relay_repo=relay,
            state_file=root / "state.json",
            prompt_file=root / "prompt.txt",
            activation_script=script,
            result_branch="results-v2",
        )

    def test_receipt_publication_refresh_failures_use_stable_bridge_error(self):
        for kind in ("runtime_error", "timeout", "launch_error"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temp:
                consumer = self._consumer(Path(temp))
                attempted = []

                def fail_fetch(args, *, timeout=60):
                    attempted.append(list(args))
                    if kind == "runtime_error":
                        raise RuntimeError("synthetic git fetch failure")
                    if kind == "timeout":
                        raise subprocess.TimeoutExpired(args, timeout=timeout)
                    raise OSError("synthetic git launch failure")

                receipt = {
                    "schema_version": 1,
                    "event_id": "0123456789abcdef0123456789abcdef",
                    "correlation_id": "00000000-0000-4000-8000-000000000343",
                    "status": "failed",
                    "recorded_at": "2027-01-01T04:00:00+00:00",
                }
                with patch("gpt_activation_consumer._run", side_effect=fail_fetch):
                    with patch("gpt_activation_consumer.subprocess.run") as subprocess_run:
                        with self.assertRaisesRegex(
                            BridgeError, "activation_receipt_refresh_failed"
                        ):
                            consumer._publish_receipt(receipt)
                self.assertEqual(len(attempted), 1)
                self.assertEqual(attempted[0][3:5], ["fetch", "--no-tags"])
                subprocess_run.assert_not_called()
                self.assertFalse((Path(temp) / "relay" / "activations").exists())


if __name__ == "__main__":
    unittest.main()
