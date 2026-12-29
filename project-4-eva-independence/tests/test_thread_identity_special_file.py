from __future__ import annotations

import datetime as dt
import hashlib
import os
import stat
import tempfile
import unittest
import uuid
from pathlib import Path

from thread_identity_state import (
    ThreadIdentityStateError,
    load_confirmed_thread_state,
    save_confirmed_thread_state,
)


class ThreadIdentitySpecialFileTests(unittest.TestCase):
    def make_receipt(self):
        response = "Potvrđen odgovor za provjeru posebne datoteke."
        timestamp = dt.datetime.now(dt.timezone.utc).isoformat()
        return {
            "schema_version": 1,
            "event_id": "d" * 32,
            "thread_id": "0123456789abcdef0123456789abcdef",
            "correlation_id": str(uuid.uuid4()),
            "status": "response_received",
            "recorded_at": timestamp,
            "response_received_at": timestamp,
            "response_sha256": hashlib.sha256(response.encode("utf-8")).hexdigest(),
            "response_text": response,
        }

    def test_fifo_state_leaf_is_rejected_without_blocking_or_replacement(self):
        if os.name != "posix" or not hasattr(os, "mkfifo"):
            self.skipTest("POSIX FIFO behavior is tested on POSIX")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "thread-state.fifo"
            os.mkfifo(target, 0o600)
            before = target.lstat()

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "thread_state_not_regular_file"
            ):
                load_confirmed_thread_state(target)

            with self.assertRaisesRegex(
                ThreadIdentityStateError, "thread_state_not_regular_file"
            ):
                save_confirmed_thread_state(
                    target,
                    thread_id="0123456789abcdef0123456789abcdef",
                    receipt=self.make_receipt(),
                )

            after = target.lstat()
            self.assertTrue(stat.S_ISFIFO(after.st_mode))
            self.assertEqual(after.st_ino, before.st_ino)
            self.assertEqual(sorted(item.name for item in root.iterdir()), [target.name])


if __name__ == "__main__":
    unittest.main()
