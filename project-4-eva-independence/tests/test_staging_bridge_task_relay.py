from __future__ import annotations

import ast
import datetime as dt
import json
import unittest
from pathlib import Path

from staging_bridge_task_relay import RelayProtocolError, StagingBridgeTaskRelay



def _class_scope_test_method_names(class_node):
    """Collect test methods defined in a class suite, including control-flow suites."""
    names = []

    def visit_suite(statements):
        for statement in statements:
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if statement.name.startswith("test_"):
                    names.append(statement.name)
                # A method's body is a separate scope; do not inspect it.
                continue
            if isinstance(statement, ast.ClassDef):
                # A nested class owns its own test methods.
                continue
            body = getattr(statement, "body", None)
            if isinstance(body, list):
                visit_suite(body)
            # Try handlers occur before its else/finally suites in source order.
            for handler in getattr(statement, "handlers", ()):
                visit_suite(handler.body)
            for field_name in ("orelse", "finalbody"):
                suite = getattr(statement, field_name, None)
                if isinstance(suite, list):
                    visit_suite(suite)
            for case in getattr(statement, "cases", ()):
                visit_suite(case.body)

    visit_suite(class_node.body)
    return names


def _module_scope_class_names(module_node):
    """Collect module-scope classes, including definitions in control-flow suites."""
    names = []

    def visit_suite(statements):
        for statement in statements:
            if isinstance(statement, ast.ClassDef):
                names.append(statement.name)
                # A class body is a separate scope.
                continue
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Function-local classes are not module-scope definitions.
                continue
            body = getattr(statement, "body", None)
            if isinstance(body, list):
                visit_suite(body)
            for handler in getattr(statement, "handlers", ()):
                visit_suite(handler.body)
            for field_name in ("orelse", "finalbody"):
                suite = getattr(statement, field_name, None)
                if isinstance(suite, list):
                    visit_suite(suite)
            for case in getattr(statement, "cases", ()):
                visit_suite(case.body)

    visit_suite(module_node.body)
    return names


class MemoryGit:
    def __init__(self):
        self.files = {}
        self.writes = []
        self.reads = []

    def read(self, branch, path):
        self.reads.append((branch, path))
        return self.files.get((branch, path))

    def create(self, branch, path, payload):
        key = (branch, path)
        if key in self.files:
            raise FileExistsError(path)
        self.files[key] = payload
        self.writes.append(key)


class StagingBridgeTaskRelayTests(unittest.TestCase):
    def setUp(self):
        self.git = MemoryGit()
        self.now = dt.datetime.now(dt.timezone.utc)
        self.relay = StagingBridgeTaskRelay(
            request_branch="requests-v2",
            result_branch="results-v2",
            read_file=self.git.read,
            create_file=self.git.create,
            now=lambda: self.now,
        )
        self.task_id = "a" * 32

    def task(self, **overrides):
        value = {
            "schema_version": 2,
            "task_id": self.task_id,
            "created_at": self.now.isoformat(),
            "expires_at": (self.now + dt.timedelta(minutes=5)).isoformat(),
            "operation": "health_check",
            "parameters": {},
        }
        value.update(overrides)
        return value

    def result(self, **overrides):
        value = {
            "schema_version": 1,
            "task_id": self.task_id,
            "operation": "health_check",
            "status": "success",
            "completed_at": (self.now + dt.timedelta(seconds=1)).isoformat(),
            "result": {"bridge_version": "0.4.0", "passed": True},
        }
        value.update(overrides)
        return json.dumps(value)

    def test_submit_writes_only_configured_staging_request_branch(self):
        receipt = self.relay.submit(self.task())
        self.assertEqual(receipt["status"], "queued")
        self.assertEqual(self.git.writes, [("requests-v2", f"tasks/{self.task_id}.json")])
        self.assertNotIn(("requests", f"tasks/{self.task_id}.json"), self.git.files)
        self.assertNotIn(("results", f"tasks/{self.task_id}.json"), self.git.files)

    def test_identical_duplicate_submission_is_idempotent(self):
        first = self.relay.submit(self.task())
        second = self.relay.submit(self.task())
        self.assertEqual(first, second)
        self.assertEqual(len(self.git.writes), 1)

    def test_conflicting_duplicate_is_rejected_without_overwrite(self):
        self.relay.submit(self.task())
        original = self.git.read("requests-v2", f"tasks/{self.task_id}.json")
        with self.assertRaisesRegex(RelayProtocolError, "task_id_conflict"):
            self.relay.submit(self.task(operation="ollama_list"))
        self.assertEqual(self.git.read("requests-v2", f"tasks/{self.task_id}.json"), original)
        self.assertEqual(len(self.git.writes), 1)

    def test_concurrent_identical_create_is_idempotent(self):
        def create_race(branch, path, payload):
            self.git.files[(branch, path)] = payload
            raise FileExistsError(path)
        relay = StagingBridgeTaskRelay(
            request_branch="requests-v2", result_branch="results-v2",
            read_file=self.git.read, create_file=create_race, now=lambda: self.now,
        )
        self.assertEqual(relay.submit(self.task())["status"], "queued")

    def test_concurrent_conflicting_create_is_rejected(self):
        def create_race(branch, path, payload):
            self.git.files[(branch, path)] = json.dumps(self.task(operation="ollama_list"))
            raise FileExistsError(path)
        relay = StagingBridgeTaskRelay(
            request_branch="requests-v2", result_branch="results-v2",
            read_file=self.git.read, create_file=create_race, now=lambda: self.now,
        )
        with self.assertRaisesRegex(RelayProtocolError, "task_id_conflict"):
            relay.submit(self.task())

    def test_rejects_default_stable_branches(self):
        for request, result in (
            ("requests", "results-v2"),
            ("requests-v2", "results"),
            ("results", "requests"),
            ("main", "results-v2"),
            ("requests-v2", "main"),
            ("master", "results-v2"),
        ):
            with self.subTest(request=request, result=result):
                with self.assertRaisesRegex(RelayProtocolError, "staging_branches_required"):
                    StagingBridgeTaskRelay(
                        request_branch=request, result_branch=result,
                        read_file=self.git.read, create_file=self.git.create,
                    )

    def test_rejects_same_or_unsafe_branch_names(self):
        for request, result in (("same", "same"), ("../requests-v2", "results-v2"), ("requests..v2", "results-v2")):
            with self.subTest(request=request, result=result):
                with self.assertRaisesRegex(RelayProtocolError, "staging_branches_required"):
                    StagingBridgeTaskRelay(
                        request_branch=request, result_branch=result,
                        read_file=self.git.read, create_file=self.git.create,
                    )

    def test_requires_schema_v2_and_valid_bridge_task(self):
        with self.assertRaisesRegex(RelayProtocolError, "invalid_task"):
            self.relay.submit(self.task(parameters={"command": "whoami"}))
        with self.assertRaisesRegex(RelayProtocolError, "schema_v2_required"):
            self.relay.submit(self.task(schema_version=1))

    def test_invalid_task_id_is_rejected_before_any_relay_read(self):
        self.git.reads.clear()
        with self.assertRaisesRegex(RelayProtocolError, "invalid_task_id"):
            self.relay.get_status("../results/escape")
        self.assertEqual(self.git.reads, [])

    def test_missing_request_fails_before_result_branch_read(self):
        with self.assertRaisesRegex(RelayProtocolError, "task_not_found"):
            self.relay.get_status(self.task_id)
        self.assertEqual(
            self.git.reads,
            [("requests-v2", f"tasks/{self.task_id}.json")],
        )

    def test_invalid_stored_request_blocks_result_branch_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        self.git.files[request_path] = json.dumps({
            "schema_version": 2,
            "task_id": self.task_id,
            "operation": "not-a-bridge-operation",
        })
        with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
            self.relay.get_status(self.task_id)
        self.assertEqual(self.git.reads, [request_path])

    def test_missing_result_is_queued_not_completed(self):
        self.relay.submit(self.task())
        self.assertEqual(self.relay.get_status(self.task_id), {"status": "queued", "task_id": self.task_id})

    def test_expired_missing_result_is_not_reported_as_queued(self):
        self.relay.submit(self.task())
        self.now += dt.timedelta(minutes=6)
        self.assertEqual(self.relay.get_status(self.task_id), {"status": "expired", "task_id": self.task_id})

    def test_success_requires_same_task_and_operation_and_exact_schema(self):
        self.relay.submit(self.task())
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = self.result()
        self.assertEqual(self.relay.get_status(self.task_id)["status"], "success")
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = self.result(task_id="b" * 32)
        with self.assertRaisesRegex(RelayProtocolError, "result_task_id_mismatch"):
            self.relay.get_status(self.task_id)
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = self.result(operation="ollama_list")
        with self.assertRaisesRegex(RelayProtocolError, "result_operation_mismatch"):
            self.relay.get_status(self.task_id)
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = self.result(extra="unexpected")
        with self.assertRaisesRegex(RelayProtocolError, "invalid_success_result_schema"):
            self.relay.get_status(self.task_id)

    def test_error_result_is_terminal_and_not_success(self):
        self.relay.submit(self.task())
        error = {
            "schema_version": 1, "task_id": self.task_id,
            "operation": "rejected_or_failed", "status": "error",
            "completed_at": (self.now + dt.timedelta(seconds=1)).isoformat(),
            "error_code": "desktop_action_not_allowed",
        }
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = json.dumps(error)
        status = self.relay.get_status(self.task_id)
        self.assertEqual(status["status"], "error")
        self.assertEqual(status["error_code"], "desktop_action_not_allowed")

    def test_bridge_task_expired_error_is_reported_as_expired(self):
        self.relay.submit(self.task())
        self.now += dt.timedelta(minutes=6)
        error = {
            "schema_version": 1, "task_id": self.task_id,
            "operation": "rejected_or_failed", "status": "error",
            "completed_at": self.now.isoformat(),
            "error_code": "task_expired",
        }
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = json.dumps(error)
        self.assertEqual(
            self.relay.get_status(self.task_id),
            {"status": "expired", "task_id": self.task_id},
        )

    def test_non_expiry_error_after_task_deadline_is_rejected(self):
        self.relay.submit(self.task())
        self.now += dt.timedelta(minutes=6)
        error = {
            "schema_version": 1, "task_id": self.task_id,
            "operation": "rejected_or_failed", "status": "error",
            "completed_at": self.now.isoformat(),
            "error_code": "execution_failed",
        }
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = json.dumps(error)
        with self.assertRaisesRegex(RelayProtocolError, "result_timestamp_out_of_range"):
            self.relay.get_status(self.task_id)

    def test_rejects_malformed_and_unknown_results(self):
        self.relay.submit(self.task())
        path = ("results-v2", f"results/{self.task_id}.json")
        for raw, expected in (("{", "invalid_result_json"), (json.dumps({"status": "done"}), "invalid_result_schema")):
            with self.subTest(raw=raw):
                self.git.files[path] = raw
                with self.assertRaisesRegex(RelayProtocolError, expected):
                    self.relay.get_status(self.task_id)

    def test_rejects_result_timestamp_outside_task_lifetime(self):
        self.relay.submit(self.task())
        late = self.now + dt.timedelta(minutes=6)
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = self.result(completed_at=late.isoformat())
        with self.assertRaisesRegex(RelayProtocolError, "result_timestamp_out_of_range"):
            self.relay.get_status(self.task_id)

    def test_rejects_duplicate_json_keys_in_bridge_results(self):
        self.relay.submit(self.task())
        path = ("results-v2", f"results/{self.task_id}.json")
        completed = (self.now + dt.timedelta(seconds=1)).isoformat()
        duplicate_top_level = (
            '{"schema_version":1,"task_id":"' + self.task_id
            + '","operation":"health_check","status":"success","status":"error",'
            + '"completed_at":"' + completed + '","result":{"passed":true}}'
        )
        duplicate_nested = (
            '{"schema_version":1,"task_id":"' + self.task_id
            + '","operation":"health_check","status":"success",'
            + '"completed_at":"' + completed + '","result":{"passed":true,"passed":false}}'
        )
        for raw in (duplicate_top_level, duplicate_nested):
            with self.subTest(raw=raw):
                self.git.files[path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "invalid_result_json"):
                    self.relay.get_status(self.task_id)

    def test_rejects_nonstandard_and_nonfinite_json_numbers(self):
        self.relay.submit(self.task())
        path = ("results-v2", f"results/{self.task_id}.json")
        valid = self.result()
        for token in ("NaN", "Infinity", "-Infinity", "1e999"):
            with self.subTest(token=token):
                raw = valid.replace('"passed": true', '"passed": ' + token)
                self.git.files[path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "invalid_result_json"):
                    self.relay.get_status(self.task_id)

    def test_rejects_json_nesting_over_portable_limit(self):
        self.relay.submit(self.task())
        path = ("results-v2", f"results/{self.task_id}.json")
        completed = (self.now + dt.timedelta(seconds=1)).isoformat()
        raw = (
            '{"schema_version":1,"task_id":"' + self.task_id
            + '","operation":"health_check","status":"success","completed_at":"'
            + completed + '","result":{"nested":' + '[' * 257 + '0' + ']' * 257 + '}}'
        )
        self.git.files[path] = raw
        with self.assertRaisesRegex(RelayProtocolError, "invalid_result_json"):
            self.relay.get_status(self.task_id)

    def test_brackets_inside_json_strings_do_not_count_as_nesting(self):
        self.relay.submit(self.task())
        path = ("results-v2", f"results/{self.task_id}.json")
        raw = self.result().replace(
            '"passed": true',
            '"passed": true, "text": "' + '[' * 300 + ']"',
        )
        self.git.files[path] = raw
        self.assertEqual(self.relay.get_status(self.task_id)["status"], "success")

    def test_wait_returns_timeout_without_fabricating_completion(self):
        self.relay.submit(self.task())
        ticks = iter([0.0, 0.0, 0.6, 1.1])
        def monotonic():
            return next(ticks)
        slept = []
        def sleep(seconds):
            slept.append(seconds)
        status = self.relay.wait_for_result(
            self.task_id, timeout_seconds=1, poll_interval=0.5,
            monotonic=monotonic, sleep=sleep,
        )
        self.assertEqual(status, {"status": "timeout", "task_id": self.task_id})
        self.assertEqual(slept, [0.5, 0.4])

    def test_wait_returns_bridge_confirmed_result(self):
        self.relay.submit(self.task())
        self.git.files[("results-v2", f"results/{self.task_id}.json")] = self.result()
        status = self.relay.wait_for_result(self.task_id, timeout_seconds=0)
        self.assertEqual(status["status"], "success")

    def test_rejects_invalid_poll_timing_and_task_ids(self):
        with self.assertRaisesRegex(RelayProtocolError, "invalid_poll_timing"):
            self.relay.wait_for_result(self.task_id, timeout_seconds=601)
        with self.assertRaisesRegex(RelayProtocolError, "invalid_task_id"):
            self.relay.get_status("../results/escape")


    def test_existing_oversized_task_is_rejected_on_submit_path(self):
        path = f"tasks/{self.task_id}.json"
        self.git.files[("requests-v2", path)] = (
            self.relay._canonical(self.task()) + (" " * 3_000_000)
        )
        with self.assertRaisesRegex(RelayProtocolError, "existing_task_invalid"):
            self.relay.submit(self.task())

    def test_concurrently_created_oversized_task_is_rejected_on_race_path(self):
        def create_oversized(branch, path, payload):
            self.git.files[(branch, path)] = payload + (" " * 3_000_000)
            raise FileExistsError(path)

        relay = StagingBridgeTaskRelay(
            request_branch="requests-v2", result_branch="results-v2",
            read_file=self.git.read, create_file=create_oversized,
            now=lambda: self.now,
        )
        with self.assertRaisesRegex(RelayProtocolError, "existing_task_invalid"):
            relay.submit(self.task())

    def test_oversized_stored_task_is_rejected_on_status_path(self):
        path = f"tasks/{self.task_id}.json"
        self.git.files[("requests-v2", path)] = (
            self.relay._canonical(self.task()) + (" " * 3_000_000)
        )
        with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
            self.relay.get_status(self.task_id)

    def test_oversized_stored_result_is_rejected_before_json_decode(self):
        self.relay.submit(self.task())
        path = ("results-v2", f"results/{self.task_id}.json")
        self.git.files[path] = self.result() + (" " * 3_000_000)
        with self.assertRaisesRegex(RelayProtocolError, "invalid_result_json"):
            self.relay.get_status(self.task_id)

    def test_task_size_limit_counts_utf8_bytes_not_characters(self):
        raw = '{"x":"€"}'
        self.assertGreater(len(raw.encode("utf-8")), len(raw))
        with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
            StagingBridgeTaskRelay._decode_object(
                raw, "stored_task_invalid", max_bytes=len(raw)
            )

    def test_mismatched_stored_request_id_blocks_result_branch_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        self.git.files[request_path] = self.relay._canonical(
            self.task(task_id="b" * 32)
        )

        with self.assertRaisesRegex(RelayProtocolError, "stored_task_mismatch"):
            self.relay.get_status(self.task_id)

        self.assertEqual(self.git.reads, [request_path])


    def test_schema_v1_stored_request_blocks_result_branch_read(self):
        # A schema-v1 task can be valid to the shared Bridge validator, but
        # the staging relay contract requires v2 and must fail before result IO.
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        self.git.files[request_path] = self.relay._canonical(
            self.task(schema_version=1)
        )

        with self.assertRaisesRegex(RelayProtocolError, "stored_task_mismatch"):
            self.relay.get_status(self.task_id)

        self.assertEqual(self.git.reads, [request_path])


    def test_malformed_and_duplicate_key_stored_requests_block_result_branch_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        valid = self.relay._canonical(self.task())
        duplicate_top_level = valid.replace(
            '"schema_version": 2,',
            '"schema_version": 2, "schema_version": 2,',
            1,
        )
        duplicate_nested = valid.replace(
            '"parameters": {}',
            '"parameters": {"x": 1, "x": 2}',
            1,
        )
        for raw in ("{", duplicate_top_level, duplicate_nested):
            with self.subTest(raw=raw):
                self.git.reads.clear()
                self.git.files[request_path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
                    self.relay.get_status(self.task_id)
                self.assertEqual(self.git.reads, [request_path])

    def test_non_object_and_nonfinite_stored_requests_block_result_branch_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        # Each payload is invalid as a stored task object under the strict decoder.
        for raw in ("[]", "null", '{"x": NaN}', '{"x": 1e999}'):
            with self.subTest(raw=raw):
                self.git.reads.clear()
                self.git.files[request_path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
                    self.relay.get_status(self.task_id)
                self.assertEqual(self.git.reads, [request_path])


    def test_scalar_root_and_signed_infinity_stored_requests_block_result_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        invalid_roots = ("0", "-1", "1.5", '"text"', "true", "false", "Infinity", "-Infinity")
        invalid_nested = ('{"x": Infinity}', '{"x": -Infinity}')
        for raw in invalid_roots + invalid_nested:
            with self.subTest(raw=raw):
                self.git.reads.clear()
                self.git.files[request_path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
                    self.relay.get_status(self.task_id)
                self.assertEqual(self.git.reads, [request_path])


    def test_mixed_json_container_nesting_limit_is_enforced(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")

        def mixed_payload(total_depth):
            parts = ['{"payload":']
            closing = []
            for index in range(total_depth - 1):
                if index % 2 == 0:
                    parts.append('{"k":')
                    closing.append("}")
                else:
                    parts.append("[")
                    closing.append("]")
            parts.append("0")
            parts.extend(reversed(closing))
            parts.append("}")
            return "".join(parts)

        at_limit = mixed_payload(256)
        decoded = StagingBridgeTaskRelay._decode_object(
            at_limit, "stored_task_invalid", max_bytes=3_000_000
        )
        self.assertIn("payload", decoded)

        too_deep = mixed_payload(257)
        self.git.files[request_path] = too_deep
        with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
            self.relay.get_status(self.task_id)
        self.assertEqual(self.git.reads, [request_path])


    def test_json_nesting_limit_is_enforced_before_result_branch_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        # The object root plus 255 nested arrays is exactly the portable limit.
        at_limit = '{"payload":' + ("[" * 255) + "0" + ("]" * 255) + "}"
        decoded = StagingBridgeTaskRelay._decode_object(
            at_limit, "stored_task_invalid", max_bytes=3_000_000
        )
        self.assertIn("payload", decoded)

        # One additional level must fail closed before any result-branch read.
        too_deep = '{"payload":' + ("[" * 256) + "0" + ("]" * 256) + "}"
        self.git.files[request_path] = too_deep
        with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
            self.relay.get_status(self.task_id)
        self.assertEqual(self.git.reads, [request_path])


    def test_escaped_brackets_and_quotes_in_stored_request_strings_do_not_count_as_nesting(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        result_path = ("results-v2", f"results/{self.task_id}.json")
        text_value = 'literal brackets [ { ] } plus quote " and slash \\'
        self.git.files[request_path] = self.relay._canonical(
            self.task(
                operation="desktop_action",
                parameters={"action": "type_text", "text": text_value},
            )
        )

        status = self.relay.get_status(self.task_id)

        self.assertEqual(status, {"status": "queued", "task_id": self.task_id})
        self.assertEqual(self.git.reads, [request_path, result_path])


    def test_invalid_json_string_escape_and_raw_control_char_block_result_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        valid = self.relay._canonical(self.task())
        invalid_escape = valid.replace(
            '"operation": "health_check"',
            '"operation": "health\\qcheck"',
            1,
        )
        raw_control = valid.replace(
            '"operation": "health_check"',
            '"operation": "health' + chr(1) + '_check"',
            1,
        )

        for raw in (invalid_escape, raw_control):
            with self.subTest(raw=repr(raw)):
                self.git.reads.clear()
                self.git.files[request_path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
                    self.relay.get_status(self.task_id)
                self.assertEqual(self.git.reads, [request_path])


    def test_escaped_unpaired_surrogates_in_stored_text_block_result_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        valid = self.relay._canonical(
            self.task(
                operation="desktop_action",
                parameters={"action": "type_text", "text": "safe"},
            )
        )
        # JSON permits escaped surrogate code units, but the relay's UTF-8
        # protocol must reject values that cannot be represented as valid UTF-8.
        malformed = [
            valid.replace('"text": "safe"', f'"text": "{escaped}"', 1)
            for escaped in (r"\ud800", r"\udfff")
        ]

        for raw in malformed:
            with self.subTest(raw=repr(raw)):
                self.git.reads.clear()
                self.git.files[request_path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
                    self.relay.get_status(self.task_id)
                self.assertEqual(self.git.reads, [request_path])


    def test_valid_surrogate_pair_in_stored_text_is_accepted(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        result_path = ("results-v2", f"results/{self.task_id}.json")
        valid = self.relay._canonical(
            self.task(
                operation="desktop_action",
                parameters={"action": "type_text", "text": "safe"},
            )
        )
        # A valid escaped high/low pair decodes to one Unicode scalar value.
        paired = valid.replace('"text": "safe"', r'"text": "\ud83d\ude00"', 1)
        self.git.files[request_path] = paired

        status = self.relay.get_status(self.task_id)

        self.assertEqual(status, {"status": "queued", "task_id": self.task_id})
        self.assertEqual(self.git.reads, [request_path, result_path])


    def test_unpaired_surrogates_in_stored_result_values_and_keys_are_rejected(self):
        self.relay.submit(self.task())
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        result_path = ("results-v2", f"results/{self.task_id}.json")
        valid = self.result()
        malformed = [
            valid.replace('"passed": true', r'"passed": true, "text": "\ud800"', 1),
            valid.replace('"passed": true', r'"passed": true, "text": "\udfff"', 1),
            valid.replace('"passed": true', r'"passed": true, "\ud800": "value"', 1),
            valid.replace('"passed": true', r'"passed": true, "\udfff": "value"', 1),
        ]

        for raw in malformed:
            with self.subTest(raw=repr(raw)):
                self.git.reads.clear()
                self.git.files[result_path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "invalid_result_json"):
                    self.relay.get_status(self.task_id)
                self.assertEqual(self.git.reads, [request_path, result_path])

        # A valid escaped pair must remain accepted and decode to one scalar.
        self.git.reads.clear()
        paired = valid.replace('"passed": true', r'"passed": true, "text": "\ud83d\ude00"', 1)
        self.git.files[result_path] = paired
        status = self.relay.get_status(self.task_id)
        self.assertEqual(status["result"]["text"], "😀")
        self.assertEqual(self.git.reads, [request_path, result_path])

    def test_valid_surrogate_pair_in_stored_result_object_key_is_accepted(self):
        self.relay.submit(self.task())
        # Exclude submit()'s own request lookup; assert only the status-read trace.
        self.git.reads.clear()
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        result_path = ("results-v2", f"results/{self.task_id}.json")
        valid = self.result()
        paired = valid.replace(
            '"passed": true',
            r'"passed": true, "\ud83d\ude00": "value"',
            1,
        )
        self.git.files[result_path] = paired

        status = self.relay.get_status(self.task_id)

        self.assertEqual(status["status"], "success")
        self.assertEqual(status["result"]["😀"], "value")
        self.assertEqual(self.git.reads, [request_path, result_path])

    def test_literal_and_escaped_surrogate_pair_duplicate_result_keys_are_rejected(self):
        self.relay.submit(self.task())
        self.git.reads.clear()
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        result_path = ("results-v2", f"results/{self.task_id}.json")
        valid = self.result()
        aliased = valid.replace(
            '"passed": true',
            '"passed": true, "😀": "first", "\\ud83d\\ude00": "second"',
            1,
        )
        self.git.files[result_path] = aliased

        with self.assertRaisesRegex(RelayProtocolError, "invalid_result_json"):
            self.relay.get_status(self.task_id)

        self.assertEqual(self.git.reads, [request_path, result_path])


    def test_distinct_unicode_normalization_forms_remain_distinct_result_keys(self):
        self.relay.submit(self.task())
        self.git.reads.clear()
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        result_path = ("results-v2", f"results/{self.task_id}.json")
        valid = self.result()
        # NFC U+00E9 and NFD U+0065 U+0301 are distinct JSON/Python strings.
        distinct = valid.replace(
            '"passed": true',
            r'"passed": true, "\u00e9": "precomposed", "e\u0301": "decomposed"',
            1,
        )
        self.git.files[result_path] = distinct

        status = self.relay.get_status(self.task_id)

        self.assertEqual(status["status"], "success")
        self.assertEqual(status["result"]["é"], "precomposed")
        self.assertEqual(status["result"]["e\u0301"], "decomposed")
        self.assertEqual(self.git.reads, [request_path, result_path])


    def test_distinct_unicode_normalization_forms_remain_distinct_stored_text(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        result_path = ("results-v2", f"results/{self.task_id}.json")
        valid = self.relay._canonical(
            self.task(
                operation="desktop_action",
                parameters={"action": "type_text", "text": "safe"},
            )
        )
        # NFC U+00E9 and NFD U+0065 U+0301 are distinct protocol strings.
        distinct = valid.replace(
            '"text": "safe"',
            r'"text": "\u00e9|e\u0301"',
            1,
        )
        self.git.files[request_path] = distinct

        status = self.relay.get_status(self.task_id)
        decoded = self.relay._decode_object(
            self.git.files[request_path], "stored_task_invalid"
        )

        self.assertEqual(status, {"status": "queued", "task_id": self.task_id})
        self.assertEqual(decoded["parameters"]["text"].split("|"), ["é", "e\u0301"])
        self.assertNotEqual(*decoded["parameters"]["text"].split("|"))
        self.assertEqual(self.git.reads, [request_path, result_path])


    def test_literal_and_escaped_surrogate_pair_duplicate_stored_request_keys_block_result_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        valid = self.relay._canonical(self.task())
        aliased = (
            valid.rstrip().removesuffix("}")
            + ', "😀": "first", "\\ud83d\\ude00": "second"}'
        )
        self.git.files[request_path] = aliased

        with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
            self.relay.get_status(self.task_id)

        # The duplicate is rejected while decoding the request, before results-v2 IO.
        self.assertEqual(self.git.reads, [request_path])


    def test_nested_literal_and_escaped_surrogate_pair_duplicate_request_keys_block_result_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        valid = self.relay._canonical(
            self.task(parameters={"nested": {"😀": "first"}})
        )
        aliased = valid.replace(
            '"😀": "first"',
            r'"😀": "first", "\ud83d\ude00": "second"',
            1,
        )
        self.git.files[request_path] = aliased

        with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
            self.relay.get_status(self.task_id)

        # Nested object_pairs_hook validation must precede all results-v2 reads.
        self.assertEqual(self.git.reads, [request_path])

    def test_array_nested_literal_and_escaped_surrogate_pair_duplicate_keys_block_result_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        valid = self.relay._canonical(
            self.task(parameters={"items": [{"nested": {"😀": "first"}}]})
        )
        aliased = valid.replace(
            '"😀": "first"',
            r'"😀": "first", "\ud83d\ude00": "second"',
            1,
        )
        self.assertEqual(json.loads(aliased)["parameters"]["items"][0]["nested"]["😀"], "second")
        self.git.files[request_path] = aliased

        with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
            self.relay.get_status(self.task_id)

        # Duplicate detection must recurse through arrays before results-v2 IO.
        self.assertEqual(self.git.reads, [request_path])


    def test_canonically_equivalent_but_distinct_unicode_keys_are_not_normalized(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        composed = "\u00e9"
        decomposed = "e\u0301"
        self.assertNotEqual(composed, decomposed)

        # Exercise the strict JSON decoder with both distinct object keys.
        # The Bridge task schema does not permit arbitrary keys in health_check
        # parameters, so keep decoder behavior separate from task-schema validity.
        raw_keys = json.dumps(
            {composed: "composed", decomposed: "decomposed"},
            ensure_ascii=False,
        )
        decoded_keys = self.relay._decode_object(raw_keys, "stored_task_invalid")
        self.assertEqual(len(decoded_keys), 2)
        self.assertEqual(decoded_keys[composed], "composed")
        self.assertEqual(decoded_keys[decomposed], "decomposed")

        # Independently prove that a schema-valid stored request still proceeds
        # to the result lookup without altering the valid request contract.
        raw_task = self.relay._canonical(self.task())
        self.git.files[request_path] = raw_task
        status = self.relay.get_status(self.task_id)
        self.assertEqual(status["status"], "queued")
        self.assertEqual(
            self.git.reads,
            [request_path, ("results-v2", f"results/{self.task_id}.json")],
        )


    def test_literal_unpaired_surrogate_stored_request_object_keys_block_result_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        valid = self.relay._canonical(self.task())
        malformed = [
            valid.rstrip().removesuffix("}") + ', "' + chr(0xD800) + '": "value"}',
            valid.rstrip().removesuffix("}") + ', "' + chr(0xDFFF) + '": "value"}',
        ]

        for raw in malformed:
            with self.subTest(raw=repr(raw)):
                self.git.reads.clear()
                self.git.files[request_path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
                    self.relay.get_status(self.task_id)
                # Literal unpaired UTF-16 code units must fail before results-v2 IO.
                self.assertEqual(self.git.reads, [request_path])


    def test_escaped_unpaired_surrogate_stored_request_object_keys_block_result_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        valid = self.relay._canonical(self.task())
        malformed = [
            valid.rstrip().removesuffix("}") + r', "\ud800": "value"}',
            valid.rstrip().removesuffix("}") + r', "\udfff": "value"}',
        ]

        for raw in malformed:
            with self.subTest(raw=repr(raw)):
                self.git.reads.clear()
                self.git.files[request_path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
                    self.relay.get_status(self.task_id)
                # Escaped lone surrogates must be rejected before results-v2 IO.
                self.assertEqual(self.git.reads, [request_path])


    def test_valid_surrogate_pair_in_stored_request_object_key_is_accepted_by_decoder(self):
        # A valid escaped UTF-16 pair is one Unicode scalar, including in keys.
        decoded = self.relay._decode_object(
            r'{"\ud83d\ude00": "value"}', "stored_task_invalid"
        )
        self.assertEqual(decoded, {"😀": "value"})


    def test_nested_literal_and_escaped_surrogate_pair_duplicate_result_keys_are_rejected(self):
        self.relay.submit(self.task())
        self.git.reads.clear()
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        result_path = ("results-v2", f"results/{self.task_id}.json")
        valid = self.result()
        aliased = valid.replace(
            '"passed": true',
            r'"passed": true, "nested": [{"😀": "first", "\ud83d\ude00": "second"}]',
            1,
        )

        # The fixture is valid JSON; ordinary decoding silently keeps the last value.
        self.assertEqual(
            json.loads(aliased)["result"]["nested"][0]["😀"],
            "second",
        )
        self.git.files[result_path] = aliased

        with self.assertRaisesRegex(RelayProtocolError, "invalid_result_json"):
            self.relay.get_status(self.task_id)

        # Duplicate detection must recurse through arrays in results as it does in requests.
        self.assertEqual(self.git.reads, [request_path, result_path])


    def test_test_method_names_are_unique_in_source(self):
        with open(__file__, encoding="utf-8") as source_file:
            tree = ast.parse(source_file.read())

        test_classes = [
            node for node in tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "StagingBridgeTaskRelayTests"
        ]
        self.assertEqual(len(test_classes), 1)
        names = _class_scope_test_method_names(test_classes[0])
        self.assertEqual(
            len(names),
            len(set(names)),
            "duplicate test method definitions silently override earlier tests",
        )

    def test_class_scope_audit_finds_methods_in_all_control_flow_suites(self):
        tree = ast.parse(
            "class Sample:\n"
            "    if True:\n"
            "        def test_if(self): pass\n"
            "    try:\n"
            "        def test_try(self): pass\n"
            "    except Exception:\n"
            "        def test_except(self): pass\n"
            "    else:\n"
            "        def test_else(self): pass\n"
            "    finally:\n"
            "        def test_finally(self): pass\n"
            "    with context():\n"
            "        def test_with(self): pass\n"
            "    for item in ():\n"
            "        def test_for(self): pass\n"
            "    while False:\n"
            "        def test_while(self): pass\n"
            "    match 1:\n"
            "        case 1:\n"
            "            def test_match(self): pass\n"
            "    def test_method_body(self):\n"
            "        def test_nested_function(self): pass\n"
            "    class Nested:\n"
            "        def test_nested_class(self): pass\n"
        )
        sample = next(node for node in tree.body if isinstance(node, ast.ClassDef))
        self.assertEqual(
            _class_scope_test_method_names(sample),
            [
                "test_if", "test_try", "test_except", "test_else",
                "test_finally", "test_with", "test_for", "test_while",
                "test_match", "test_method_body",
            ],
        )

    def test_project_test_suite_has_unique_test_method_definitions(self):
        tests_dir = Path(__file__).parent
        for test_path in sorted(tests_dir.glob("test_*.py")):
            with self.subTest(test_file=test_path.name):
                tree = ast.parse(test_path.read_text(encoding="utf-8"))
                for node in ast.walk(tree):
                    if not isinstance(node, ast.ClassDef):
                        continue
                    names = _class_scope_test_method_names(node)
                    self.assertEqual(
                        len(names),
                        len(set(names)),
                        f"duplicate test method definitions in {test_path.name}::{node.name}",
                    )

    def test_module_scope_audit_finds_shadowed_classes_in_control_flow(self):
        tree = ast.parse(
            "if True:\n"
            "    class SampleTests: pass\n"
            "class SampleTests: pass\n"
            "def helper():\n"
            "    class LocalTests: pass\n"
            "class Container:\n"
            "    class NestedTests: pass\n"
        )
        self.assertEqual(
            _module_scope_class_names(tree),
            ["SampleTests", "SampleTests", "Container"],
        )

    def test_project_test_suite_has_unique_module_scope_class_definitions(self):
        tests_dir = Path(__file__).parent
        for test_path in sorted(tests_dir.glob("test_*.py")):
            with self.subTest(test_file=test_path.name):
                tree = ast.parse(test_path.read_text(encoding="utf-8"))
                names = _module_scope_class_names(tree)
                self.assertEqual(
                    len(names),
                    len(set(names)),
                    f"duplicate module-scope class definitions in {test_path.name}",
                )


    def test_module_scope_class_audit_covers_all_control_flow_suites(self):
        tree = ast.parse(
            "if True:\n"
            "    class SampleTests: pass\n"
            "try:\n"
            "    class TryTests: pass\n"
            "except Exception:\n"
            "    class ExceptTests: pass\n"
            "else:\n"
            "    class ElseTests: pass\n"
            "finally:\n"
            "    class FinallyTests: pass\n"
            "with context():\n"
            "    class WithTests: pass\n"
            "for item in ():\n"
            "    class ForTests: pass\n"
            "while False:\n"
            "    class WhileTests: pass\n"
            "match 1:\n"
            "    case 1:\n"
            "        class MatchTests: pass\n"
            "async def helper():\n"
            "    class LocalTests: pass\n"
            "class Container:\n"
            "    class NestedTests: pass\n"
        )
        self.assertEqual(
            _module_scope_class_names(tree),
            [
                "SampleTests", "TryTests", "ExceptTests", "ElseTests",
                "FinallyTests", "WithTests", "ForTests", "WhileTests",
                "MatchTests", "Container",
            ],
        )


    def test_module_and_class_scope_audits_recurse_through_nested_control_flow(self):
        tree = ast.parse(
            "if True:\n"
            "    try:\n"
            "        with context():\n"
            "            class DeepModuleTests: pass\n"
            "    except Exception:\n"
            "        for item in ():\n"
            "            class ExceptLoopTests: pass\n"
            "class Container:\n"
            "    if True:\n"
            "        try:\n"
            "            def test_deep(self): pass\n"
            "        except Exception:\n"
            "            def test_except(self): pass\n"
            "    else:\n"
            "        def test_else(self): pass\n"
            "def helper():\n"
            "    class LocalTests: pass\n"
        )
        self.assertEqual(
            _module_scope_class_names(tree),
            ["DeepModuleTests", "ExceptLoopTests", "Container"],
        )
        container = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "Container"
        )
        self.assertEqual(
            _class_scope_test_method_names(container),
            ["test_deep", "test_except", "test_else"],
        )



    def test_class_scope_audit_counts_async_test_methods_and_detects_shadowing(self):
        tree = ast.parse(
            "class AsyncTests:\\n"
            "    async def test_shadowed(self): pass\\n"
            "    if True:\\n"
            "        async def test_shadowed(self): pass\\n"
            "    def test_parent(self):\\n"
            "        async def test_nested_async(self): pass\\n"
        )
        sample = next(node for node in tree.body if isinstance(node, ast.ClassDef))
        names = _class_scope_test_method_names(sample)
        self.assertEqual(names, ["test_shadowed", "test_shadowed", "test_parent"])
        self.assertNotIn("test_nested_async", names)
        self.assertNotEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
