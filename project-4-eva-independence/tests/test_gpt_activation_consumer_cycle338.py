"""Spiral cycle 338: normalize receipt-existence lookup launch and timeout failures."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class ReceiptExistsLookupFailureTests(unittest.TestCase):
    def test_receipt_exists_normalizes_lookup_timeout_and_launch_error(self):
        failures = (
            ("timeout", lambda args, **kwargs: (_ for _ in ()).throw(
                subprocess.TimeoutExpired(args, timeout=kwargs.get("timeout", 20))
            )),
            ("launch_error", lambda args, **kwargs: (_ for _ in ()).throw(
                OSError("synthetic git launch failure")
            )),
        )
        for name, failure in failures:
            with self.subTest(failure=name), tempfile.TemporaryDirectory() as temp:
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
                )
                with patch("gpt_activation_consumer.subprocess.run", side_effect=failure):
                    with self.assertRaisesRegex(
                        BridgeError, "activation_receipt_lookup_failed"
                    ):
                        consumer._receipt_exists("a" * 32)


if __name__ == "__main__":
    unittest.main()
