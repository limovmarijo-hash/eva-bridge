"""Spiral cycle 339: normalize git refresh process failures."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class ActivationRefreshFailureTests(unittest.TestCase):
    def test_refresh_normalizes_fetch_switch_and_pull_failures(self):
        for stage, expected_calls in (("fetch", 1), ("switch", 2), ("pull", 3)):
            for failure in ("timeout", "launch_error"):
                with self.subTest(stage=stage, failure=failure), tempfile.TemporaryDirectory() as temp:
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
                    attempted = []

                    def fake_run(args, *, timeout=60):
                        attempted.append(list(args))
                        command = args[3]
                        if command == stage:
                            if failure == "timeout":
                                raise subprocess.TimeoutExpired(args, timeout=timeout)
                            raise OSError("synthetic git launch failure")
                        return ""

                    with patch("gpt_activation_consumer._run", side_effect=fake_run):
                        with self.assertRaisesRegex(BridgeError, "activation_refresh_failed"):
                            consumer._refresh()

                    self.assertEqual(len(attempted), expected_calls)
                    self.assertEqual(attempted[-1][3], stage)


if __name__ == "__main__":
    unittest.main()
