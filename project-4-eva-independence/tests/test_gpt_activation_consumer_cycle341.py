"""Spiral cycle 341: normalize event listing and read process failures."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eva_local_bridge import BridgeError
from gpt_activation_consumer import ActivationConsumer


class ActivationEventReadFailureTests(unittest.TestCase):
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

    @staticmethod
    def _raise_failure(kind, args, timeout):
        if kind == "runtime_error":
            raise RuntimeError("synthetic git command failure")
        if kind == "timeout":
            raise subprocess.TimeoutExpired(args, timeout=timeout)
        raise OSError("synthetic git process launch failure")

    def test_event_listing_failures_use_stable_bridge_error(self):
        for kind in ("runtime_error", "timeout", "launch_error"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temp:
                consumer = self._consumer(Path(temp))
                attempted = []

                def fake_run(args, *, timeout=60):
                    attempted.append(list(args))
                    self._raise_failure(kind, args, timeout)

                with patch("gpt_activation_consumer._run", side_effect=fake_run):
                    with self.assertRaisesRegex(BridgeError, "activation_event_list_failed"):
                        consumer._event_paths()

                self.assertEqual(len(attempted), 1)
                self.assertEqual(attempted[0][3:6], ["ls-tree", "-r", "--name-only"])

    def test_event_read_failures_use_stable_bridge_error(self):
        event_path = "events/0123456789abcdef0123456789abcdef.json"
        for kind in ("runtime_error", "timeout", "launch_error"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temp:
                consumer = self._consumer(Path(temp))
                attempted = []

                def fake_run(args, *, timeout=60):
                    attempted.append(list(args))
                    self._raise_failure(kind, args, timeout)

                with patch("gpt_activation_consumer._run", side_effect=fake_run):
                    with self.assertRaisesRegex(BridgeError, "activation_event_read_failed"):
                        consumer._read_event(event_path)

                self.assertEqual(len(attempted), 1)
                self.assertEqual(attempted[0][3], "show")
                self.assertTrue(attempted[0][4].endswith(event_path))


if __name__ == "__main__":
    unittest.main()
