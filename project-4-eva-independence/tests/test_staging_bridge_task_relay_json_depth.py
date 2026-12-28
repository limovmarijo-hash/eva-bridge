from __future__ import annotations

import unittest

from staging_bridge_task_relay import RelayProtocolError, StagingBridgeTaskRelay


class RelayJsonDepthGuardTests(unittest.TestCase):
    def test_deeply_nested_json_is_normalized_to_protocol_error(self):
        # Python's JSON decoder raises RecursionError before schema validation
        # for sufficiently deep nesting. Untrusted relay content must not leak
        # that implementation exception to callers.
        raw = '{"result":' + ("[" * 1500) + "0" + ("]" * 1500) + "}"
        with self.assertRaisesRegex(RelayProtocolError, "invalid_result_json"):
            StagingBridgeTaskRelay._decode_object(raw, "invalid_result_json")

    def test_normal_json_and_duplicate_key_behavior_are_preserved(self):
        self.assertEqual(
            StagingBridgeTaskRelay._decode_object('{"ok":true}', "bad"),
            {"ok": True},
        )
        with self.assertRaisesRegex(RelayProtocolError, "bad"):
            StagingBridgeTaskRelay._decode_object('{"ok":true,"ok":false}', "bad")


if __name__ == "__main__":
    unittest.main()
