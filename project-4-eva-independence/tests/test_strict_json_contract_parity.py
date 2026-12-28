from __future__ import annotations

import datetime as dt
import json
import sys
import unittest

from eva_local_bridge import BridgeError, _strict_json_object, validate_task
from staging_bridge_task_relay import RelayProtocolError, StagingBridgeTaskRelay


class StrictJsonContractParityTests(unittest.TestCase):
    """The Bridge and staging relay must assign the same meaning to JSON."""

    @staticmethod
    def _bridge(raw: str):
        return _strict_json_object(raw, "invalid_json")

    @staticmethod
    def _relay(raw: str):
        return StagingBridgeTaskRelay._decode_object(raw, "invalid_json")

    def assert_both_accept(self, raw: str):
        bridge_value = self._bridge(raw)
        relay_value = self._relay(raw)
        self.assertEqual(bridge_value, relay_value)

    def assert_both_reject(self, raw: str):
        with self.assertRaises(BridgeError):
            self._bridge(raw)
        with self.assertRaises(RelayProtocolError):
            self._relay(raw)

    def test_bridge_and_relay_reject_oversized_task_documents(self):
        now = dt.datetime.now(dt.timezone.utc)
        task = {
            "schema_version": 2,
            "task_id": "a" * 32,
            "created_at": now.isoformat(),
            "expires_at": (now + dt.timedelta(hours=1)).isoformat(),
            "operation": "health_check",
            "parameters": {},
        }
        raw = json.dumps(task) + (" " * 3_000_001)
        with self.assertRaises(BridgeError):
            validate_task(raw)
        with self.assertRaises(RelayProtocolError):
            StagingBridgeTaskRelay._decode_object(
                raw, "stored_task_invalid", max_bytes=3_000_000
            )

    def test_both_accept_valid_nested_json_and_escaped_delimiters(self):
        raw = json.dumps({
            "nested": {"items": [True, False, None, 1, 1.25, 1e308]},
            "text": 'brackets [{}] and escaped quote: "',
        })
        self.assert_both_accept(raw)

    def test_both_accept_exact_portable_nesting_limit(self):
        raw = '{"nested":' + ('[' * 255) + '0' + (']' * 255) + '}'
        self.assert_both_accept(raw)

    def test_both_reject_duplicate_keys_at_every_object_depth(self):
        cases = (
            '{"status":"success","status":"error"}',
            '{"outer":{"value":1,"value":2}}',
        )
        for raw in cases:
            with self.subTest(raw=raw):
                self.assert_both_reject(raw)

    def test_extreme_integer_digit_limit_is_rejected_consistently(self):
        get_limit = getattr(sys, "get_int_max_str_digits", None)
        digit_limit = get_limit() if get_limit is not None else 0
        # Python 3.11+ may reject oversized integer tokens during json.loads.
        # Older runtimes (or an explicitly disabled limit) accept the same
        # valid JSON, so assert parity in either runtime configuration.
        digits = digit_limit + 1 if digit_limit else 5000
        raw = '{"value":' + ('9' * digits) + '}'
        if digit_limit:
            self.assert_both_reject(raw)
        else:
            self.assert_both_accept(raw)

    def test_both_reject_nonstandard_and_nonfinite_numbers(self):
        for token in ("NaN", "Infinity", "-Infinity", "1e999"):
            with self.subTest(token=token):
                self.assert_both_reject('{"value":' + token + '}')

    def test_both_reject_excessive_nesting(self):
        raw = '{"nested":' + ('[' * 256) + '0' + (']' * 256) + '}'
        self.assert_both_reject(raw)

    def test_both_reject_non_object_roots_and_malformed_json(self):
        for raw in ("[]", "null", '"text"', "{", '{"value":]'):
            with self.subTest(raw=raw):
                self.assert_both_reject(raw)


if __name__ == "__main__":
    unittest.main()
