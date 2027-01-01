"""Spiral cycle 342: normalize activation receipt read timeouts."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class ActivationReceiptReadTimeoutTests(unittest.TestCase):
    def test_receipt_git_show_timeout_uses_stable_bridge_error(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay,
                state_file=root / "state.json",
                prompt_file=root / "prompt.txt",
                activation_script=script,
                result_branch="results-v2",
            )
            event_id = "0123456789abcdef0123456789abcdef"
            attempted = []

            def timeout(args, *, timeout=60):
                attempted.append(list(args))
                raise subprocess.TimeoutExpired(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=timeout):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_invalid"):
                    consumer._read_receipt(event_id)

            self.assertEqual(len(attempted), 1)
            self.assertEqual(attempted[0][3], "show")
            self.assertTrue(attempted[0][4].endswith(f"activations/{event_id}.json"))


if __name__ == "__main__":
    unittest.main()
