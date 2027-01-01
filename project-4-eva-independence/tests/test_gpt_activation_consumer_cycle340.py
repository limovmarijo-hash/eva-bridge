"""Spiral cycle 340: normalize tracking-branch creation failures."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class ActivationRefreshFallbackFailureTests(unittest.TestCase):
    def test_tracking_branch_creation_failure_is_normalized(self):
        for failure in ("runtime_error", "timeout", "launch_error"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as temp:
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
                    if args[3] == "switch" and "-c" not in args:
                        raise RuntimeError("existing local branch is absent")
                    if args[3] == "switch" and "-c" in args:
                        if failure == "runtime_error":
                            raise RuntimeError("tracking branch creation failed")
                        if failure == "timeout":
                            raise subprocess.TimeoutExpired(args, timeout=timeout)
                        raise OSError("synthetic git launch failure")
                    return ""

                with patch("gpt_activation_consumer._run", side_effect=fake_run):
                    with self.assertRaisesRegex(BridgeError, "activation_refresh_failed"):
                        consumer._refresh()

                self.assertEqual(len(attempted), 3)
                self.assertEqual(attempted[0][3], "fetch")
                self.assertEqual(attempted[1][3], "switch")
                self.assertNotIn("-c", attempted[1])
                self.assertEqual(attempted[2][3], "switch")
                self.assertIn("-c", attempted[2])
                self.assertIn("--track", attempted[2])


if __name__ == "__main__":
    unittest.main()
