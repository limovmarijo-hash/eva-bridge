import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from development_handoff import build_handoff_event
from gpt_activation_consumer import ActivationConsumer, BridgeError, EVENT_RE, MAX_ACTIVATION_RESPONSE_BYTES, _read_activation_response, build_activation_prompt, configure_logging, _load_config, _ConsumerFileHandler


class ActivationConsumerTests(unittest.TestCase):
    def test_activation_response_reader_accepts_exact_byte_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "response.json"
            raw = b'{"ok":true}' + b" " * (MAX_ACTIVATION_RESPONSE_BYTES - len(b'{"ok":true}'))
            path.write_bytes(raw)

            self.assertEqual(len(raw), MAX_ACTIVATION_RESPONSE_BYTES)
            self.assertEqual(_read_activation_response(path), {"ok": True})

    def test_activation_response_reader_rejects_oversized_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "response.json"
            path.write_bytes(b'{"ok":true}' + b" " * MAX_ACTIVATION_RESPONSE_BYTES)

            with self.assertRaisesRegex(ValueError, "^activation_response_too_large$"):
                _read_activation_response(path)

    def test_activation_response_reader_normalizes_deep_json_recursion(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "response.json"
            path.write_text("[" * 10_000 + "0" + "]" * 10_000, encoding="utf-8")

            self.assertLess(path.stat().st_size, MAX_ACTIVATION_RESPONSE_BYTES)
            with self.assertRaisesRegex(ValueError, "^activation_response_invalid_json$"):
                _read_activation_response(path)

    def test_activation_response_reader_rejects_invalid_utf8_and_ambiguous_json(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "response.json"
            path.write_bytes(b'{"ok":"' + bytes([0xff]) + b'"}')
            with self.assertRaises(UnicodeError):
                _read_activation_response(path)

            path.write_text('{"ok":true,"ok":false}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "^duplicate_json_key$"):
                _read_activation_response(path)

            path.write_text('{"value":NaN}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "^nonstandard_json_constant$"):
                _read_activation_response(path)


    def test_consumer_rejects_unsafe_git_remote_names(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            for remote in ("--upload-pack=bad", "bad remote", "../origin", ".hidden", "trailing.", "origin.lock"):
                with self.subTest(remote=remote):
                    with self.assertRaisesRegex(BridgeError, "invalid_activation_remote"):
                        ActivationConsumer(
                            relay_repo=relay, state_file=root / "state.json",
                            prompt_file=root / "prompt.txt", activation_script=script,
                            remote=remote,
                        )
            accepted = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                remote="backup-remote_1",
            )
            self.assertEqual(accepted.remote_ref, "refs/remotes/backup-remote_1/results")

    def test_consumer_rejects_unsafe_git_result_branch_names(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            for branch in (
                "nested//results", "results/.hidden", "results/trailing.",
                "results/cache.lock", "results/@{1}", "@",
            ):
                with self.subTest(branch=branch):
                    with self.assertRaisesRegex(BridgeError, "invalid_activation_result_branch"):
                        ActivationConsumer(
                            relay_repo=relay, state_file=root / "state.json",
                            prompt_file=root / "prompt.txt", activation_script=script,
                            result_branch=branch,
                        )
            accepted = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="archive/results-2026",
            )
            self.assertEqual(accepted.remote_ref, "refs/remotes/origin/archive/results-2026")

    def test_configure_logging_isolates_consumer_logger_and_persists_status(self):
        import io
        import logging

        with tempfile.TemporaryDirectory() as temp:
            root_logger = logging.getLogger()
            consumer_logger = logging.getLogger("gpt_activation_consumer")
            previous_consumer_level = consumer_logger.level
            previous_consumer_propagate = consumer_logger.propagate
            previous_root_level = root_logger.level
            previous_root_handlers = tuple(root_logger.handlers)
            sentinel_stream = io.StringIO()
            sentinel = logging.StreamHandler(sentinel_stream)
            root_logger.addHandler(sentinel)
            log_file = Path(temp) / "consumer.log"
            try:
                configure_logging(log_file)
                owned_handlers = [
                    handler for handler in consumer_logger.handlers
                    if isinstance(handler, logging.FileHandler)
                    and Path(handler.baseFilename).resolve() == log_file.resolve()
                ]
                self.assertEqual(len(owned_handlers), 1)
                self.assertEqual(consumer_logger.level, logging.INFO)
                self.assertFalse(consumer_logger.propagate)
                self.assertEqual(root_logger.level, previous_root_level)
                self.assertEqual(tuple(root_logger.handlers), previous_root_handlers + (sentinel,))
                self.assertIn(sentinel, root_logger.handlers)
                self.assertFalse(sentinel_stream.closed)

                consumer_logger.info("activation_consumer status=response_received")
                for handler in owned_handlers:
                    handler.flush()
                self.assertEqual(sentinel_stream.getvalue(), "")
                self.assertTrue(log_file.is_file())
                self.assertIn(
                    "activation_consumer status=response_received",
                    log_file.read_text(encoding="utf-8"),
                )

                configure_logging(log_file)
                matching_handlers = [
                    handler for handler in consumer_logger.handlers
                    if isinstance(handler, logging.FileHandler)
                    and Path(handler.baseFilename).resolve() == log_file.resolve()
                ]
                self.assertEqual(len(matching_handlers), 1)
                self.assertEqual(root_logger.level, previous_root_level)
                self.assertEqual(tuple(root_logger.handlers), previous_root_handlers + (sentinel,))
                self.assertFalse(sentinel_stream.closed)
            finally:
                # Close only the file handler owned by this test.
                for handler in tuple(consumer_logger.handlers):
                    if (
                        isinstance(handler, logging.FileHandler)
                        and Path(handler.baseFilename).resolve() == log_file.resolve()
                    ):
                        consumer_logger.removeHandler(handler)
                        handler.close()
                root_logger.removeHandler(sentinel)
                sentinel.close()
                sentinel_stream.close()
                consumer_logger.setLevel(previous_consumer_level)
                consumer_logger.propagate = previous_consumer_propagate

    def test_configure_logging_replaces_only_consumer_owned_handler_on_path_change(self):
        import io
        import logging

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            consumer_logger = logging.getLogger("gpt_activation_consumer")
            previous_level = consumer_logger.level
            previous_propagate = consumer_logger.propagate
            previous_handlers = tuple(consumer_logger.handlers)
            external_stream = io.StringIO()
            external_handler = logging.StreamHandler(external_stream)
            host_file_handler = logging.FileHandler(root / "host-owned.log", encoding="utf-8")
            # Simulate a host using the former duck-typed marker name.
            host_file_handler._eva_consumer_owned = True
            old_path = root / "old-consumer.log"
            new_path = root / "new-consumer.log"
            consumer_logger.addHandler(external_handler)
            consumer_logger.addHandler(host_file_handler)
            old_handler = None
            new_handler = None
            try:
                configure_logging(old_path)
                old_handlers = [
                    handler for handler in consumer_logger.handlers
                    if isinstance(handler, logging.FileHandler)
                    and Path(handler.baseFilename).resolve() == old_path.resolve()
                ]
                self.assertEqual(len(old_handlers), 1)
                old_handler = old_handlers[0]
                self.assertIsInstance(old_handler, _ConsumerFileHandler)

                configure_logging(new_path)
                self.assertNotIn(old_handler, consumer_logger.handlers)
                self.assertIsNone(old_handler.stream)
                new_handlers = [
                    handler for handler in consumer_logger.handlers
                    if isinstance(handler, logging.FileHandler)
                    and Path(handler.baseFilename).resolve() == new_path.resolve()
                ]
                self.assertEqual(len(new_handlers), 1)
                new_handler = new_handlers[0]
                self.assertIn(external_handler, consumer_logger.handlers)
                self.assertFalse(external_stream.closed)
                self.assertIn(host_file_handler, consumer_logger.handlers)
                self.assertIsNotNone(host_file_handler.stream)
                self.assertTrue(getattr(host_file_handler, "_eva_consumer_owned", False))

                configure_logging(new_path)
                matching_handlers = [
                    handler for handler in consumer_logger.handlers
                    if isinstance(handler, logging.FileHandler)
                    and Path(handler.baseFilename).resolve() == new_path.resolve()
                ]
                self.assertEqual(len(matching_handlers), 1)

                consumer_logger.info("activation_consumer status=rotated_log")
                new_handler.flush()
                self.assertIn("activation_consumer status=rotated_log", external_stream.getvalue())
                self.assertIn("activation_consumer status=rotated_log", new_path.read_text(encoding="utf-8"))
                self.assertTrue(old_path.is_file())
                self.assertEqual(old_path.read_text(encoding="utf-8"), "")
            finally:
                for handler in tuple(consumer_logger.handlers):
                    if handler not in previous_handlers and (
                        handler is external_handler
                        or isinstance(handler, _ConsumerFileHandler)
                    ):
                        consumer_logger.removeHandler(handler)
                        handler.close()
                if external_handler in consumer_logger.handlers:
                    consumer_logger.removeHandler(external_handler)
                if host_file_handler in consumer_logger.handlers:
                    consumer_logger.removeHandler(host_file_handler)
                host_file_handler.close()
                external_handler.close()
                external_stream.close()
                consumer_logger.setLevel(previous_level)
                consumer_logger.propagate = previous_propagate

    def test_configure_logging_does_not_reuse_host_file_handler_at_same_path(self):
        import logging

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            consumer_logger = logging.getLogger("gpt_activation_consumer")
            previous_level = consumer_logger.level
            previous_propagate = consumer_logger.propagate
            previous_handlers = tuple(consumer_logger.handlers)
            shared_path = root / "shared.log"
            rotated_path = root / "rotated.log"
            host_handler = logging.FileHandler(shared_path, encoding="utf-8")
            host_handler.setLevel(logging.WARNING)
            consumer_logger.addHandler(host_handler)
            owned_handler = None
            rotated_handler = None
            try:
                configure_logging(shared_path)
                owned = [
                    handler for handler in consumer_logger.handlers
                    if isinstance(handler, _ConsumerFileHandler)
                ]
                self.assertEqual(len(owned), 1)
                owned_handler = owned[0]
                self.assertIsNot(owned_handler, host_handler)
                self.assertIn(host_handler, consumer_logger.handlers)
                self.assertIsNotNone(host_handler.stream)
                self.assertEqual(host_handler.level, logging.WARNING)

                configure_logging(shared_path)
                owned = [
                    handler for handler in consumer_logger.handlers
                    if isinstance(handler, _ConsumerFileHandler)
                ]
                self.assertEqual(owned, [owned_handler])

                configure_logging(rotated_path)
                self.assertNotIn(owned_handler, consumer_logger.handlers)
                self.assertIsNone(owned_handler.stream)
                self.assertIn(host_handler, consumer_logger.handlers)
                self.assertIsNotNone(host_handler.stream)
                self.assertEqual(host_handler.level, logging.WARNING)

                rotated = [
                    handler for handler in consumer_logger.handlers
                    if isinstance(handler, _ConsumerFileHandler)
                ]
                self.assertEqual(len(rotated), 1)
                rotated_handler = rotated[0]
                consumer_logger.info("consumer_owned_handler_writes_after_rotation")
                rotated_handler.flush()
                self.assertEqual(shared_path.read_text(encoding="utf-8"), "")
                self.assertIn(
                    "consumer_owned_handler_writes_after_rotation",
                    rotated_path.read_text(encoding="utf-8"),
                )
            finally:
                for handler in tuple(consumer_logger.handlers):
                    if handler not in previous_handlers:
                        consumer_logger.removeHandler(handler)
                        handler.close()
                if host_handler in consumer_logger.handlers:
                    consumer_logger.removeHandler(host_handler)
                host_handler.close()
                consumer_logger.setLevel(previous_level)
                consumer_logger.propagate = previous_propagate

    def test_configure_logging_deduplicates_consumer_handlers_for_same_path(self):
        import logging

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "duplicate.log"
            consumer_logger = logging.getLogger("gpt_activation_consumer")
            previous_level = consumer_logger.level
            previous_propagate = consumer_logger.propagate
            previous_handlers = tuple(consumer_logger.handlers)
            first = _ConsumerFileHandler(path, encoding="utf-8")
            duplicate = _ConsumerFileHandler(path, encoding="utf-8")
            first.setLevel(logging.WARNING)
            duplicate.setLevel(logging.ERROR)
            consumer_logger.addHandler(first)
            consumer_logger.addHandler(duplicate)
            try:
                configure_logging(path)
                owned = [
                    handler for handler in consumer_logger.handlers
                    if isinstance(handler, _ConsumerFileHandler)
                    and Path(handler.baseFilename).resolve() == path.resolve()
                ]
                self.assertEqual(owned, [first])
                self.assertIn(first, consumer_logger.handlers)
                self.assertNotIn(duplicate, consumer_logger.handlers)
                self.assertIsNotNone(first.stream)
                self.assertIsNone(duplicate.stream)
                self.assertEqual(first.level, logging.INFO)

                consumer_logger.info("single_consumer_log_record")
                first.flush()
                contents = path.read_text(encoding="utf-8")
                self.assertEqual(contents.count("single_consumer_log_record"), 1)
            finally:
                for handler in tuple(consumer_logger.handlers):
                    if handler not in previous_handlers:
                        consumer_logger.removeHandler(handler)
                        handler.close()
                for handler in (first, duplicate):
                    if handler in consumer_logger.handlers:
                        consumer_logger.removeHandler(handler)
                    handler.close()
                consumer_logger.setLevel(previous_level)
                consumer_logger.propagate = previous_propagate

    def test_consumer_config_rejects_ambiguous_and_nonstandard_json(self):
        cases = (
            ("duplicate_root_key", '{"relay_repo":"one","relay_repo":"two","state_file":"state","prompt_file":"prompt","activation_script":"activate"}'),
            ("nan_extension", '{"relay_repo":"one","state_file":"state","prompt_file":"prompt","activation_script":"activate","extension":NaN}'),
            ("positive_infinity", '{"relay_repo":"one","state_file":"state","prompt_file":"prompt","activation_script":"activate","extension":Infinity}'),
            ("negative_infinity", '{"relay_repo":"one","state_file":"state","prompt_file":"prompt","activation_script":"activate","extension":-Infinity}'),
            ("non_object_root", '[]'),
        )
        for case, raw in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "consumer.json"
                path.write_text(raw, encoding="utf-8")
                with self.assertRaisesRegex(BridgeError, "activation_config_invalid"):
                    _load_config(path)

    def test_consumer_config_accepts_valid_utf8_bom_json(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "consumer.json"
            path.write_text('{"relay_repo":"relay","state_file":"state","prompt_file":"prompt","activation_script":"activate","poll_seconds":30}', encoding="utf-8-sig")
            self.assertEqual(
                _load_config(path),
                {"relay_repo": "relay", "state_file": "state", "prompt_file": "prompt", "activation_script": "activate", "poll_seconds": 30},
            )
    def test_consumer_config_rejects_invalid_field_types_and_missing_paths(self):
        cases = (
            '{"state_file":"state","prompt_file":"prompt","activation_script":"activate"}',
            '{"relay_repo":7,"state_file":"state","prompt_file":"prompt","activation_script":"activate"}',
            '{"relay_repo":" ","state_file":"state","prompt_file":"prompt","activation_script":"activate"}',
            '{"relay_repo":"relay","state_file":"state","prompt_file":"prompt","activation_script":"activate","log_file":null}',
            '{"relay_repo":"relay","state_file":"state","prompt_file":"prompt","activation_script":"activate","remote":false}',
            '{"relay_repo":"relay","state_file":"state","prompt_file":"prompt","activation_script":"activate","result_branch":""}',
            '{"relay_repo":"relay","state_file":"state","prompt_file":"prompt","activation_script":"activate","poll_seconds":true}',
            '{"relay_repo":"relay","state_file":"state","prompt_file":"prompt","activation_script":"activate","poll_seconds":30.5}',
            '{"relay_repo":"relay","state_file":"state","prompt_file":"prompt","activation_script":"activate","poll_seconds":"thirty"}',
        )
        for raw in cases:
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "consumer.json"
                path.write_text(raw, encoding="utf-8")
                with self.assertRaisesRegex(BridgeError, "activation_config_invalid"):
                    _load_config(path)

    def test_consumer_config_accepts_valid_optional_fields_and_numeric_poll_string(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "consumer.json"
            raw = (
                '{"relay_repo":"relay","state_file":"state","prompt_file":"prompt",'
                '"activation_script":"activate","log_file":"log","lock_file":"lock",'
                '"remote":"origin","result_branch":"results","poll_seconds":"45"}'
            )
            path.write_text(raw, encoding="utf-8")
            self.assertEqual(_load_config(path)["poll_seconds"], "45")

    def event(self):
        return build_handoff_event({
            "task_id": "activation-test-1",
            "objective": "Verify reciprocal development",
            "summary": "Completed one bounded task and recorded the result",
            "status": "completed",
            "completed_steps": 2,
        })

    def test_event_path_pattern_matches_exact_immutable_event_name(self):
        event = self.event()
        self.assertIsNotNone(EVENT_RE.fullmatch(f"events/{event['event_id']}.json"))
        self.assertIsNone(EVENT_RE.fullmatch(f"events/{event['event_id']}.txt"))

    def test_prompt_contains_event_and_safety_constraints(self):
        prompt = build_activation_prompt(self.event(), "corr-123")
        self.assertIn("activation-test-1", prompt)
        self.assertIn("provjeri ih izravno prije zaključaka", prompt)
        self.assertIn("najnovije Project 4 pull requestove", prompt)
        self.assertNotIn("eva/local-bridge-2026-12-24", prompt)
        self.assertNotIn("PR-a #7", prompt)
        self.assertIn("Ne spajaj PR u main", prompt)
        self.assertIn("free-only", prompt)
        self.assertIn("EVA_GPT_RESPONSE_BEGIN:corr-123", prompt)
        self.assertIn("EVA_GPT_RESPONSE_END:corr-123", prompt)

    def test_consumer_records_claim_before_activation_and_receipt_after(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            state = {"schema_version": 1, "events": {}}
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            receipts = []
            consumer._publish_receipt = receipts.append

            def fake_activation(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                correlation = args[args.index("-CorrelationId") + 1]
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": correlation,
                    "thread_id": "0123456789abcdef0123456789abcdef",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "response_text": "Verified test response",
                }), encoding="utf-8")
                return "EVA_GPT_HANDOFF_SUBMITTED\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

            with patch("gpt_activation_consumer._run", side_effect=fake_activation):
                self.assertEqual(consumer.process_one(), "response_received")
            self.assertEqual(state["events"][event["event_id"]]["status"], "response_received")
            self.assertEqual(state["events"][event["event_id"]]["response_text"], "Verified test response")
            self.assertEqual(receipts[0]["status"], "response_received")
            self.assertNotIn("response_text", receipts[0])
            self.assertEqual(
                receipts[0]["response_sha256"],
                state["events"][event["event_id"]]["response_sha256"],
            )
            self.assertEqual(receipts[0]["thread_id"], "0123456789abcdef0123456789abcdef")
            self.assertTrue((root / "prompt.txt").exists())


    def test_persisted_correlated_response_survives_launcher_nonzero_exit(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            state = {"schema_version": 1, "events": {}}
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            receipts = []
            consumer._publish_receipt = receipts.append

            def failed_after_persisting_response(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                correlation = args[args.index("-CorrelationId") + 1]
                now = dt.datetime.now(dt.timezone.utc).isoformat()
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": correlation,
                    "thread_id": "0123456789abcdef0123456789abcdef",
                    "submitted_at": now,
                    "captured_at": now,
                    "response_text": "Durably captured despite launcher exit",
                }), encoding="utf-8")
                raise RuntimeError("simulated post-capture PowerShell failure")

            with patch("gpt_activation_consumer._run", side_effect=failed_after_persisting_response):
                self.assertEqual(consumer.process_one(), "response_received")
            record = state["events"][event["event_id"]]
            self.assertEqual(record["status"], "response_received")
            self.assertEqual(record["response_text"], "Durably captured despite launcher exit")
            self.assertTrue(record["response_verified"])
            self.assertEqual(receipts[0]["status"], "response_received")
            self.assertNotIn("response_text", receipts[0])
            self.assertEqual(
                receipts[0]["response_sha256"],
                record["response_sha256"],
            )
            self.assertEqual(receipts[0]["thread_id"], "0123456789abcdef0123456789abcdef")

    def test_recovered_response_rejects_nonstandard_json_constants(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant), tempfile.TemporaryDirectory() as temp:
                event = self.event()
                root = Path(temp)
                relay = root / "relay"
                relay.mkdir()
                (relay / ".git").mkdir()
                script = root / "activate.ps1"
                script.write_text("# test double", encoding="utf-8")
                consumer = ActivationConsumer(
                    relay_repo=relay, state_file=root / "state.json",
                    prompt_file=root / "prompt.txt", activation_script=script,
                )
                state = {"schema_version": 1, "events": {}}
                consumer._state = lambda: state
                consumer._refresh = lambda: None
                consumer._receipt_exists = lambda event_id: False
                consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
                consumer._read_event = lambda path: event
                receipts = []
                consumer._publish_receipt = receipts.append

                def failed_after_invalid_response(args, timeout=60):
                    response_path = Path(args[args.index("-ResponseFile") + 1])
                    correlation = args[args.index("-CorrelationId") + 1]
                    now = dt.datetime.now(dt.timezone.utc).isoformat()
                    response_path.write_text(
                        '{"schema_version":1,"correlation_id":"' + correlation
                        + '","thread_id":"0123456789abcdef0123456789abcdef",'
                        + '"captured_at":"' + now
                        + '","response_text":"Must not be recovered","extension":'
                        + constant + '}',
                        encoding="utf-8",
                    )
                    raise RuntimeError("simulated post-capture failure")

                with patch("gpt_activation_consumer._run", side_effect=failed_after_invalid_response):
                    self.assertEqual(consumer.process_one(), "failed")
                record = state["events"][event["event_id"]]
                self.assertEqual(record["status"], "failed")
                self.assertNotIn("response_text", record)
                self.assertEqual(receipts[0]["status"], "failed")

    def test_response_with_wrong_correlation_is_not_accepted(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            state = {"schema_version": 1, "events": {}}
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            receipts = []
            consumer._publish_receipt = receipts.append

            def fake_activation(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": "wrong-correlation",
                    "response_text": "Not this event's answer",
                }), encoding="utf-8")
                return "EVA_GPT_HANDOFF_SUBMITTED\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

            with patch("gpt_activation_consumer._run", side_effect=fake_activation):
                self.assertEqual(consumer.process_one(), "submitted_attempted")
            self.assertFalse(state["events"][event["event_id"]].get("response_verified", False))
            self.assertNotIn("response_text", state["events"][event["event_id"]])
            self.assertEqual(receipts[0]["status"], "submitted_attempted")

    def test_response_rejects_boolean_schema_version_and_duplicate_json_keys(self):
        for case in ("boolean_schema_version", "duplicate_correlation_key", "nan_extension", "positive_infinity_extension", "negative_infinity_extension"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                event = self.event()
                root = Path(temp)
                relay = root / "relay"
                relay.mkdir()
                (relay / ".git").mkdir()
                script = root / "activate.ps1"
                script.write_text("# test double", encoding="utf-8")
                consumer = ActivationConsumer(
                    relay_repo=relay, state_file=root / "state.json",
                    prompt_file=root / "prompt.txt", activation_script=script,
                )
                state = {"schema_version": 1, "events": {}}
                consumer._state = lambda: state
                consumer._refresh = lambda: None
                consumer._receipt_exists = lambda event_id: False
                consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
                consumer._read_event = lambda path: event
                receipts = []
                consumer._publish_receipt = receipts.append

                def fake_activation(args, timeout=60):
                    response_path = Path(args[args.index("-ResponseFile") + 1])
                    correlation = args[args.index("-CorrelationId") + 1]
                    captured = dt.datetime.now(dt.timezone.utc).isoformat()
                    payload = {
                        "schema_version": True if case == "boolean_schema_version" else 1,
                        "correlation_id": correlation,
                        "thread_id": "0123456789abcdef0123456789abcdef",
                        "captured_at": captured,
                        "response_text": "Must not be accepted",
                    }
                    if case == "duplicate_correlation_key":
                        raw = (
                            '{"schema_version":1,"correlation_id":"' + correlation
                            + '","correlation_id":"' + correlation
                            + '","thread_id":"0123456789abcdef0123456789abcdef",'
                            + '"captured_at":"' + captured
                            + '","response_text":"Must not be accepted"}'
                        )
                    elif case in ("nan_extension", "positive_infinity_extension", "negative_infinity_extension"):
                        constant = {
                            "nan_extension": "NaN",
                            "positive_infinity_extension": "Infinity",
                            "negative_infinity_extension": "-Infinity",
                        }[case]
                        raw = (
                            '{"schema_version":1,"correlation_id":"' + correlation
                            + '","thread_id":"0123456789abcdef0123456789abcdef",'
                            + '"captured_at":"' + captured
                            + '","response_text":"Must not be accepted","extension":' + constant + '}'
                        )
                    else:
                        raw = json.dumps(payload)
                    response_path.write_text(raw, encoding="utf-8")
                    return "EVA_GPT_HANDOFF_SUBMITTED\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

                with patch("gpt_activation_consumer._run", side_effect=fake_activation):
                    self.assertEqual(consumer.process_one(), "submitted_attempted")
                record = state["events"][event["event_id"]]
                self.assertFalse(record.get("response_verified", False))
                self.assertNotIn("response_text", record)
                self.assertEqual(receipts[0]["status"], "submitted_attempted")

    def test_claimed_event_is_not_replayed_after_uncertain_crash(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            state = {"schema_version": 1, "events": {
                event["event_id"]: {"status": "claimed", "correlation_id": "prior"}
            }}
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            with patch("gpt_activation_consumer._run") as run:
                self.assertEqual(consumer.process_one(), "idle")
                run.assert_not_called()

    def test_submitted_receipt_is_retried_without_relaunching_gpt(self):
        event = self.event()
        correlation = "prior-correlation"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            state = {"schema_version": 1, "events": {
                event["event_id"]: {
                    "status": "submitted_attempted",
                    "correlation_id": correlation,
                    "submitted_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
            }}
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            receipts = []
            consumer._publish_receipt = receipts.append
            with patch.object(consumer, "_read_event") as read_event:
                self.assertEqual(consumer.process_one(), "idle")
                read_event.assert_not_called()
            self.assertEqual(len(receipts), 1)
            self.assertEqual(receipts[0]["correlation_id"], correlation)

    def test_existing_remote_receipt_prevents_duplicate_activation(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            consumer._state = lambda: {"schema_version": 1, "events": {}}
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: True
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            with patch.object(consumer, "_read_event") as read_event:
                self.assertEqual(consumer.process_one(), "idle")
                read_event.assert_not_called()
            self.assertFalse((root / "prompt.txt").exists())

    def test_expired_event_is_not_activated(self):
        event = self.event()
        event["created_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=2)).isoformat()
        event["expires_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)).isoformat()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            state = {"schema_version": 1, "events": {}}
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            self.assertEqual(consumer.process_one(), "idle")
            self.assertEqual(state["events"][event["event_id"]]["status"], "expired")



    def test_refresh_and_event_listing_use_configured_result_branch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            with patch("gpt_activation_consumer._run", return_value="") as run:
                consumer._refresh()
                consumer._event_paths()
            calls = [call.args[0] for call in run.call_args_list]
            self.assertIn("+refs/heads/results-v2:refs/remotes/origin/results-v2", calls[0])
            self.assertEqual(calls[1][-2:], ["switch", "results-v2"])
            self.assertEqual(calls[2][-3:], ["--ff-only", "origin", "results-v2"])
            self.assertEqual(calls[3][-1], "origin/results-v2")

    def test_publish_receipt_pushes_to_configured_result_branch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1, "event_id": "a" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000001",
                "status": "failed", "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            import subprocess
            subprocess_commands = []
            def fake_subprocess(args, **kwargs):
                subprocess_commands.append(args)
                if "ls-tree" in args:
                    return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
                if "diff" in args:
                    return subprocess.CompletedProcess(args, 1, stdout="", stderr="")
                if "show" in args and args[-1].startswith("HEAD:activations/"):
                    expected = (
                        json.dumps(receipt, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
                    ).encode("utf-8")
                    return subprocess.CompletedProcess(args, 0, stdout=expected, stderr=b"")
                raise AssertionError(args)
            with patch("gpt_activation_consumer.subprocess.run", side_effect=fake_subprocess), \
                 patch("gpt_activation_consumer._run", return_value="") as run:
                consumer._publish_receipt(receipt)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertTrue(any(command[-1] == "HEAD:results-v2" for command in commands))
            self.assertTrue(any("origin/results-v2" in command for command in subprocess_commands))

    def test_publish_receipt_commits_only_receipt_and_preserves_unrelated_staged_changes(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "init", str(relay)], check=True, capture_output=True, text=True)

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "tracked.txt").write_text("baseline\n", encoding="utf-8")
            (relay / "deleted.txt").write_text("baseline deletion target\n", encoding="utf-8")
            git("add", "tracked.txt", "deleted.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            deleted = relay / "deleted.txt"
            deleted.unlink()
            git("rm", "deleted.txt")
            tracked = relay / "tracked.txt"
            tracked.write_text("local staged modification must remain unpublished\n", encoding="utf-8")
            git("add", "tracked.txt")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("must remain staged and unpublished\n", encoding="utf-8")
            git("add", "unrelated.txt")

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "a" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000001",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            consumer._publish_receipt(receipt)

            published = git("show", f"origin/results-v2:activations/{event_id}.json")
            self.assertIn(event_id, published.stdout)
            self.assertEqual(git("show", "origin/results-v2:tracked.txt").stdout, "baseline\n")
            self.assertEqual(git("show", "origin/results-v2:deleted.txt").stdout, "baseline deletion target\n")
            self.assertNotEqual(
                subprocess.run(
                    ["git", "-C", str(relay), "show", "origin/results-v2:unrelated.txt"],
                    capture_output=True, text=True,
                ).returncode,
                0,
            )
            self.assertEqual(
                git("diff", "--cached", "--name-only").stdout.splitlines(),
                ["deleted.txt", "tracked.txt", "unrelated.txt"],
            )


    def test_receipt_push_retry_preserves_staged_and_unstaged_work(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            peer = root / "peer"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            for name, value in (
                ("tracked.txt", "baseline\n"),
                ("deleted.txt", "baseline deletion target\n"),
                ("unstaged.txt", "baseline unstaged\n"),
            ):
                (relay / name).write_text(value, encoding="utf-8")
            git("add", "tracked.txt", "deleted.txt", "unstaged.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            subprocess.run(
                ["git", "clone", "--branch", "results-v2", str(remote), str(peer)],
                check=True, capture_output=True, text=True,
            )

            def peer_git(*args):
                return subprocess.run(
                    ["git", "-C", str(peer), *args],
                    check=True, capture_output=True, text=True,
                )

            peer_git("config", "user.name", "Concurrent writer")
            peer_git("config", "user.email", "peer@example.invalid")
            (peer / "remote.txt").write_text("concurrent remote commit\n", encoding="utf-8")
            peer_git("add", "remote.txt")
            peer_git("commit", "-m", "concurrent remote advance")
            peer_git("push", "origin", "results-v2")
            git("fetch", "origin")

            deleted = relay / "deleted.txt"
            deleted.unlink()
            git("rm", "deleted.txt")
            (relay / "tracked.txt").write_text(
                "local staged modification\n", encoding="utf-8"
            )
            git("add", "tracked.txt")
            (relay / "unrelated.txt").write_text(
                "local staged addition\n", encoding="utf-8"
            )
            git("add", "unrelated.txt")
            (relay / "unstaged.txt").write_text(
                "local unstaged modification\n", encoding="utf-8"
            )
            (relay / "untracked.txt").write_text(
                "local untracked addition\n", encoding="utf-8"
            )

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "b" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000002",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            consumer._publish_receipt(receipt)
            git("fetch", "origin")

            published = git("show", f"origin/results-v2:activations/{event_id}.json")
            self.assertIn(event_id, published.stdout)
            self.assertEqual(
                git("show", "origin/results-v2:remote.txt").stdout,
                "concurrent remote commit\n",
            )
            self.assertEqual(
                git("show", "origin/results-v2:tracked.txt").stdout, "baseline\n"
            )
            self.assertEqual(
                git("show", "origin/results-v2:deleted.txt").stdout,
                "baseline deletion target\n",
            )
            self.assertEqual(
                git("show", "origin/results-v2:unstaged.txt").stdout,
                "baseline unstaged\n",
            )
            self.assertNotEqual(
                subprocess.run(
                    ["git", "-C", str(relay), "show", "origin/results-v2:unrelated.txt"],
                    capture_output=True, text=True,
                ).returncode,
                0,
            )
            self.assertEqual(
                git("diff", "--cached", "--name-only").stdout.splitlines(),
                ["deleted.txt", "tracked.txt", "unrelated.txt"],
            )
            self.assertEqual(
                git("diff", "--name-only").stdout.splitlines(),
                ["unstaged.txt"],
            )
            self.assertTrue((relay / "untracked.txt").exists())
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.strip(), ""
            )

    def test_expired_relay_event_is_persisted_as_expired_without_repeated_rejection(self):
        event = self.event()
        event["created_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=2)).isoformat()
        event["expires_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)).isoformat()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            with patch("gpt_activation_consumer._run", return_value=json.dumps(event)) as run:
                self.assertEqual(consumer.process_one(), "idle")
                self.assertEqual(consumer.process_one(), "idle")
            state = json.loads((root / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["events"][event["event_id"]]["status"], "expired")
            self.assertEqual(run.call_count, 1)


    def test_missing_or_malformed_thread_id_is_not_accepted(self):
        for thread_id in (None, "bad thread id"):
            event = self.event()
            with self.subTest(thread_id=thread_id), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                relay = root / "relay"
                relay.mkdir()
                (relay / ".git").mkdir()
                script = root / "activate.ps1"
                script.write_text("# test double", encoding="utf-8")
                consumer = ActivationConsumer(
                    relay_repo=relay, state_file=root / "state.json",
                    prompt_file=root / "prompt.txt", activation_script=script,
                )
                state = {"schema_version": 1, "events": {}}
                consumer._state = lambda: state
                consumer._refresh = lambda: None
                consumer._receipt_exists = lambda event_id: False
                consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
                consumer._read_event = lambda path: event
                receipts = []
                consumer._publish_receipt = receipts.append

                def fake_activation(args, timeout=60):
                    response_path = Path(args[args.index("-ResponseFile") + 1])
                    correlation = args[args.index("-CorrelationId") + 1]
                    payload = {
                        "schema_version": 1,
                        "correlation_id": correlation,
                        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                        "response_text": "Must not be accepted without a valid thread ID",
                    }
                    if thread_id is not None:
                        payload["thread_id"] = thread_id
                    response_path.write_text(json.dumps(payload), encoding="utf-8")
                    return "EVA_GPT_HANDOFF_SUBMITTED\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

                with patch("gpt_activation_consumer._run", side_effect=fake_activation):
                    self.assertEqual(consumer.process_one(), "submitted_attempted")
                self.assertNotIn("response_text", state["events"][event["event_id"]])
                self.assertEqual(receipts[0]["status"], "submitted_attempted")

    def test_launcher_failure_recovery_rejects_ambiguous_response_envelopes(self):
        for case in ("boolean_schema_version", "duplicate_correlation_key"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                event = self.event()
                root = Path(temp)
                relay = root / "relay"
                relay.mkdir()
                (relay / ".git").mkdir()
                script = root / "activate.ps1"
                script.write_text("# test double", encoding="utf-8")
                consumer = ActivationConsumer(
                    relay_repo=relay, state_file=root / "state.json",
                    prompt_file=root / "prompt.txt", activation_script=script,
                )
                state = {"schema_version": 1, "events": {}}
                consumer._state = lambda: state
                consumer._refresh = lambda: None
                consumer._receipt_exists = lambda event_id: False
                consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
                consumer._read_event = lambda path: event
                receipts = []
                consumer._publish_receipt = receipts.append

                def failed_after_writing_ambiguous_response(args, timeout=60):
                    response_path = Path(args[args.index("-ResponseFile") + 1])
                    correlation = args[args.index("-CorrelationId") + 1]
                    captured = dt.datetime.now(dt.timezone.utc).isoformat()
                    if case == "duplicate_correlation_key":
                        raw = (
                            '{"schema_version":1,"correlation_id":"' + correlation
                            + '","correlation_id":"' + correlation
                            + '","thread_id":"0123456789abcdef0123456789abcdef",'
                            + '"captured_at":"' + captured
                            + '","response_text":"Must not be accepted"}'
                        )
                    else:
                        raw = json.dumps({
                            "schema_version": True,
                            "correlation_id": correlation,
                            "thread_id": "0123456789abcdef0123456789abcdef",
                            "captured_at": captured,
                            "response_text": "Must not be accepted",
                        })
                    response_path.write_text(raw, encoding="utf-8")
                    raise RuntimeError("simulated launcher failure after ambiguous response")

                with patch(
                    "gpt_activation_consumer._run",
                    side_effect=failed_after_writing_ambiguous_response,
                ):
                    self.assertEqual(consumer.process_one(), "failed")
                record = state["events"][event["event_id"]]
                self.assertEqual(record["status"], "failed")
                self.assertNotIn("response_text", record)
                self.assertFalse(record.get("response_verified", False))
                self.assertEqual(receipts[0]["status"], "failed")
                self.assertNotIn("response_text", receipts[0])


    def test_existing_remote_receipts_are_validated_before_acknowledgement(self):
        import hashlib
        import subprocess

        event_id = "a" * 32
        response_text = "Previously verified response"
        valid = {
            "schema_version": 1,
            "event_id": event_id,
            "correlation_id": "prior-correlation",
            "status": "response_received",
            "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "thread_id": "0123456789abcdef0123456789abcdef",
            "response_sha256": hashlib.sha256(response_text.encode("utf-8")).hexdigest(),
            "response_text": response_text,
        }
        malformed = (
            (
                "duplicate_key",
                '{"schema_version":1,"schema_version":1,"event_id":"' + event_id
                + '","correlation_id":"prior","status":"failed","recorded_at":"'
                + dt.datetime.now(dt.timezone.utc).isoformat() + '"}',
            ),
            (
                "boolean_schema_version",
                json.dumps({**valid, "schema_version": True}),
            ),
            (
                "wrong_event_id",
                json.dumps({**valid, "event_id": "b" * 32}),
            ),
            (
                "response_digest_mismatch",
                json.dumps({**valid, "response_text": "tampered"}),
            ),
            (
                "nan_in_extension_field",
                '{"schema_version":1,"event_id":"' + event_id
                + '","correlation_id":"prior","status":"failed","recorded_at":"'
                + dt.datetime.now(dt.timezone.utc).isoformat() + '","extension":NaN}',
            ),
            (
                "positive_infinity_in_extension_field",
                '{"schema_version":1,"event_id":"' + event_id
                + '","correlation_id":"prior","status":"failed","recorded_at":"'
                + dt.datetime.now(dt.timezone.utc).isoformat() + '","extension":Infinity}',
            ),
            (
                "negative_infinity_in_extension_field",
                '{"schema_version":1,"event_id":"' + event_id
                + '","correlation_id":"prior","status":"failed","recorded_at":"'
                + dt.datetime.now(dt.timezone.utc).isoformat() + '","extension":-Infinity}',
            ),
        )

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            listing = subprocess.CompletedProcess(
                ["git"], 0,
                stdout=f"100644 blob {'c' * 40}\\tactivations/{event_id}.json\n",
                stderr="",
            )
            with (
                patch("gpt_activation_consumer.subprocess.run", return_value=listing),
                patch("gpt_activation_consumer._run", return_value=json.dumps(valid)),
            ):
                self.assertTrue(consumer._receipt_exists(event_id))

            minimized = {key: value for key, value in valid.items() if key != "response_text"}
            with (
                patch("gpt_activation_consumer.subprocess.run", return_value=listing),
                patch("gpt_activation_consumer._run", return_value=json.dumps(minimized)),
            ):
                self.assertTrue(consumer._receipt_exists(event_id))

            for case, raw in malformed:
                with self.subTest(case=case):
                    with (
                        patch("gpt_activation_consumer.subprocess.run", return_value=listing),
                        patch("gpt_activation_consumer._run", return_value=raw),
                    ):
                        with self.assertRaisesRegex(BridgeError, "activation_receipt_invalid"):
                            consumer._receipt_exists(event_id)



    def test_state_rejects_duplicate_json_keys_and_boolean_schema_version(self):
        cases = (
            ("duplicate_root_key", '{"schema_version":1,"events":{},"events":{}}'),
            ("duplicate_nested_key", '{"schema_version":1,"events":{"x":{},"x":{}}}'),
            ("boolean_schema_version", '{"schema_version":true,"events":{}}'),
            ("nan_in_nested_event", '{"schema_version":1,"events":{"x":{"value":NaN}}}'),
            ("positive_infinity_in_nested_event", '{"schema_version":1,"events":{"x":{"value":Infinity}}}'),
            ("negative_infinity_in_root", '{"schema_version":1,"events":{},"extra":-Infinity}'),
        )
        for case, raw in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                relay = root / "relay"
                relay.mkdir()
                (relay / ".git").mkdir()
                script = root / "activate.ps1"
                script.write_text("# test double", encoding="utf-8")
                state_file = root / "state.json"
                state_file.write_text(raw, encoding="utf-8")
                consumer = ActivationConsumer(
                    relay_repo=relay, state_file=state_file,
                    prompt_file=root / "prompt.txt", activation_script=script,
                )
                with self.assertRaisesRegex(BridgeError, "activation_state_invalid"):
                    consumer._state()

    def test_verified_response_is_durable_locally_but_absent_from_public_receipt(self):
        event = self.event()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            relay.mkdir()
            (relay / ".git").mkdir()
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            state_file = root / "state.json"
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=state_file,
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            receipts = []
            consumer._publish_receipt = receipts.append

            def fake_activation(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                correlation = args[args.index("-CorrelationId") + 1]
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": correlation,
                    "thread_id": "0123456789abcdef0123456789abcdef",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "response_text": "Persist this verified response locally",
                }), encoding="utf-8")
                return "EVA_GPT_HANDOFF_SUBMITTED\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

            with patch("gpt_activation_consumer._run", side_effect=fake_activation):
                self.assertEqual(consumer.process_one(), "response_received")

            persisted = json.loads(state_file.read_text(encoding="utf-8"))
            record = persisted["events"][event["event_id"]]
            self.assertEqual(
                record["response_text"],
                "Persist this verified response locally",
            )
            self.assertTrue(record["response_verified"])
            self.assertEqual(
                record["response_sha256"],
                __import__("hashlib").sha256(
                    record["response_text"].encode("utf-8")
                ).hexdigest(),
            )
            self.assertEqual(len(receipts), 1)
            self.assertEqual(receipts[0]["status"], "response_received")
            self.assertNotIn("response_text", receipts[0])
            self.assertEqual(receipts[0]["response_sha256"], record["response_sha256"])

            # Simulate a fresh consumer process after the writer has completed.
            restarted = ActivationConsumer(
                relay_repo=relay, state_file=state_file,
                prompt_file=root / "prompt.txt", activation_script=script,
            )
            reloaded = restarted._state()
            reloaded_record = reloaded["events"][event["event_id"]]
            self.assertEqual(
                reloaded_record["response_text"],
                "Persist this verified response locally",
            )
            self.assertTrue(reloaded_record["response_verified"])
            self.assertEqual(
                reloaded_record["response_sha256"],
                record["response_sha256"],
            )


    def test_receipt_retry_retains_stash_when_rebase_recovery_fails(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            staged = relay / "staged.txt"
            staged.write_text("valuable staged work\n", encoding="utf-8")
            git("add", "staged.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("valuable untracked work\n", encoding="utf-8")

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "c" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000003",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0

            def fail_publication_recovery(args, timeout=60):
                nonlocal push_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                if len(args) > 3 and args[3] == "pull":
                    raise RuntimeError("simulated rebase recovery failure")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_publication_recovery,
            ):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_refresh_failed"):
                    consumer._publish_receipt(receipt)

            stash_ids = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(stash_ids), 1)
            saved = git("stash", "show", "-p", "--include-untracked", "stash@{0}").stdout
            self.assertIn("valuable staged work", saved)
            self.assertIn("valuable untracked work", saved)
            self.assertEqual(git("status", "--porcelain", "--untracked-files=all").stdout, "")
            self.assertIn(
                event_id,
                git("show", f"HEAD:activations/{event_id}.json").stdout,
            )
            self.assertEqual(
                subprocess.run(
                    ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                     "origin/results-v2", "--", f"activations/{event_id}.json"],
                    check=True, capture_output=True, text=True,
                ).stdout,
                "",
            )


    def test_receipt_retry_retains_stash_when_restore_apply_fails(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            staged = relay / "staged.txt"
            staged.write_text("valuable staged work\n", encoding="utf-8")
            git("add", "staged.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("valuable untracked work\n", encoding="utf-8")

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "d" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000004",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0

            def fail_restore_apply(args, timeout=60):
                nonlocal push_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "apply":
                    raise RuntimeError("simulated stash restore failure")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_restore_apply,
            ):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_stash_failed"):
                    consumer._publish_receipt(receipt)

            stash_ids = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(stash_ids), 1)
            saved = git("stash", "show", "-p", "--include-untracked", "stash@{0}").stdout
            self.assertIn("valuable staged work", saved)
            self.assertIn("valuable untracked work", saved)
            self.assertIn(
                event_id,
                git("show", f"HEAD:activations/{event_id}.json").stdout,
            )
            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(remote_receipt, "")


    def test_receipt_retry_retains_mixed_worktree_and_index_when_restore_apply_fails(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            (relay / "tracked-modified.txt").write_text(
                "original tracked content\n", encoding="utf-8"
            )
            (relay / "tracked-deleted.txt").write_text(
                "tracked content to delete\n", encoding="utf-8"
            )
            (relay / "tracked-unstaged.txt").write_text(
                "original unstaged content\n", encoding="utf-8"
            )
            git("add", "baseline.txt", "tracked-modified.txt",
                "tracked-deleted.txt", "tracked-unstaged.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            (relay / "tracked-modified.txt").write_text(
                "valuable staged modification\n", encoding="utf-8"
            )
            git("add", "tracked-modified.txt")
            (relay / "tracked-deleted.txt").unlink()
            git("add", "tracked-deleted.txt")
            (relay / "staged-added.txt").write_text(
                "valuable staged addition\n", encoding="utf-8"
            )
            git("add", "staged-added.txt")
            (relay / "tracked-unstaged.txt").write_text(
                "valuable unstaged modification\n", encoding="utf-8"
            )
            (relay / "untracked.txt").write_text(
                "valuable untracked work\n", encoding="utf-8"
            )

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "e" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000005",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0

            def fail_restore_apply(args, timeout=60):
                nonlocal push_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "apply":
                    raise RuntimeError("simulated stash restore failure")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_restore_apply,
            ):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_stash_failed"):
                    consumer._publish_receipt(receipt)

            stash_ids = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(stash_ids), 1)
            saved = git(
                "stash", "show", "-p", "--include-untracked", "stash@{0}"
            ).stdout
            for expected in (
                "valuable staged modification",
                "tracked content to delete",
                "valuable staged addition",
                "valuable unstaged modification",
                "valuable untracked work",
            ):
                self.assertIn(expected, saved)
            self.assertIn(
                event_id,
                git("show", f"HEAD:activations/{event_id}.json").stdout,
            )
            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(remote_receipt, "")


    def test_receipt_retry_keeps_restored_work_and_stash_when_drop_fails(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            staged = relay / "staged.txt"
            staged.write_text("valuable staged work\n", encoding="utf-8")
            git("add", "staged.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("valuable untracked work\n", encoding="utf-8")

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "f" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000006",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0

            def fail_stash_drop(args, timeout=60):
                nonlocal push_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "drop":
                    raise RuntimeError("simulated stash cleanup failure")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_stash_drop,
            ):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_stash_failed"):
                    consumer._publish_receipt(receipt)

            stash_ids = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(stash_ids), 1)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "A  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "valuable staged work\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "valuable untracked work\n",
            )
            self.assertIn(
                event_id,
                git("show", f"HEAD:activations/{event_id}.json").stdout,
            )
            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(remote_receipt, "")


    def test_receipt_retry_preserves_preexisting_stash_and_drops_only_new_stash(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            # An unrelated stash predating this receipt retry must survive.
            (relay / "preexisting.txt").write_text(
                "preexisting stash payload\n", encoding="utf-8"
            )
            git("add", "preexisting.txt")
            git("stash", "push", "--include-untracked", "-m", "preexisting user work")
            preexisting_stashes = git(
                "stash", "list", "--format=%H"
            ).stdout.splitlines()
            self.assertEqual(len(preexisting_stashes), 1)
            preexisting_sha = preexisting_stashes[0]

            staged = relay / "staged.txt"
            staged.write_text("receipt retry staged payload\n", encoding="utf-8")
            git("add", "staged.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("receipt retry untracked payload\n", encoding="utf-8")

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "a" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000007",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0

            def reject_first_push(args, timeout=60):
                nonlocal push_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=reject_first_push,
            ):
                consumer._publish_receipt(receipt)

            remaining_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(remaining_stashes, [preexisting_sha])
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "A  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "receipt retry staged payload\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "receipt retry untracked payload\n",
            )
            self.assertEqual(push_attempts, 2)
            git("fetch", "origin")
            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(
                remote_receipt.strip(), f"activations/{event_id}.json"
            )



    def test_receipt_retry_preserves_multiple_preexisting_stashes(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            # Two unrelated stashes predate this retry; both identities must survive.
            for name, payload in (
                ("preexisting-one.txt", "first preexisting payload\n"),
                ("preexisting-two.txt", "second preexisting payload\n"),
            ):
                (relay / name).write_text(payload, encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", f"preexisting {name}")
            preexisting_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(preexisting_stashes), 2)

            staged = relay / "staged.txt"
            staged.write_text("receipt retry staged payload\n", encoding="utf-8")
            git("add", "staged.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("receipt retry untracked payload\n", encoding="utf-8")

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "b" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000008",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0

            def reject_first_push(args, timeout=60):
                nonlocal push_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=reject_first_push,
            ):
                consumer._publish_receipt(receipt)

            remaining_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(remaining_stashes, preexisting_stashes)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "A  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "receipt retry staged payload\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "receipt retry untracked payload\n",
            )
            self.assertEqual(push_attempts, 2)
            git("fetch", "origin")
            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(
                remote_receipt.strip(), f"activations/{event_id}.json"
            )

    def test_receipt_retry_preserves_multiple_preexisting_stashes_when_drop_fails(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            for name, payload in (
                ("preexisting-one.txt", "first preexisting payload\n"),
                ("preexisting-two.txt", "second preexisting payload\n"),
            ):
                (relay / name).write_text(payload, encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", f"preexisting {name}")
            preexisting_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(preexisting_stashes), 2)

            staged = relay / "staged.txt"
            staged.write_text("receipt retry staged payload\n", encoding="utf-8")
            git("add", "staged.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("receipt retry untracked payload\n", encoding="utf-8")

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "c" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000009",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0

            def fail_stash_drop(args, timeout=60):
                nonlocal push_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "drop":
                    raise RuntimeError("simulated stash cleanup failure")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_stash_drop,
            ):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_stash_failed"):
                    consumer._publish_receipt(receipt)

            remaining_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            # Cleanup failed, so the newly created recovery stash must remain
            # above both unrelated pre-existing stashes.
            self.assertEqual(len(remaining_stashes), 3)
            self.assertNotIn(remaining_stashes[0], preexisting_stashes)
            self.assertEqual(remaining_stashes[1:], preexisting_stashes)
            for stash_ref, expected_payload in zip(
                ("stash@{1}", "stash@{2}"),
                ("second preexisting payload", "first preexisting payload"),
            ):
                saved = git(
                    "stash", "show", "-p", "--include-untracked", stash_ref
                ).stdout
                self.assertIn(expected_payload, saved)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                "A  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "receipt retry staged payload\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "receipt retry untracked payload\n",
            )
            self.assertEqual(push_attempts, 1)
            self.assertIn(
                event_id,
                git("show", f"HEAD:activations/{event_id}.json").stdout,
            )
            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(remote_receipt, "")




    def test_receipt_retry_preserves_work_when_recovery_stash_creation_fails(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            (relay / "preexisting.txt").write_text(
                "pre-existing stash payload\n", encoding="utf-8"
            )
            git("add", "preexisting.txt")
            git("stash", "push", "--include-untracked", "-m", "pre-existing")
            preexisting_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(preexisting_stashes), 1)

            (relay / "baseline.txt").write_text(
                "baseline with unstaged work\n", encoding="utf-8"
            )
            (relay / "staged.txt").write_text(
                "receipt retry staged payload\n", encoding="utf-8"
            )
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text(
                "receipt retry untracked payload\n", encoding="utf-8"
            )

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "d" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000010",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0
            stash_attempts = 0

            def fail_recovery_stash_creation(args, timeout=60):
                nonlocal push_attempts, stash_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    stash_attempts += 1
                    raise RuntimeError("simulated recovery stash creation failure")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_recovery_stash_creation,
            ):
                with self.assertRaisesRegex(
                    BridgeError, "activation_receipt_stash_failed"
                ):
                    consumer._publish_receipt(receipt)

            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.splitlines(),
                preexisting_stashes,
            )
            saved = git(
                "stash", "show", "-p", "--include-untracked", "stash@{0}"
            ).stdout
            self.assertIn("pre-existing stash payload", saved)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                " M baseline.txt\nA  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "baseline.txt").read_text(encoding="utf-8"),
                "baseline with unstaged work\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "receipt retry staged payload\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "receipt retry untracked payload\n",
            )
            self.assertEqual(push_attempts, 1)
            self.assertEqual(stash_attempts, 1)
            self.assertIn(
                event_id,
                git("show", f"HEAD:activations/{event_id}.json").stdout,
            )
            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(remote_receipt, "")



    def test_receipt_retry_preserves_work_and_multiple_stashes_when_recovery_stash_creation_fails(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            for name, payload in (
                ("preexisting-one.txt", "first pre-existing stash payload\n"),
                ("preexisting-two.txt", "second pre-existing stash payload\n"),
            ):
                (relay / name).write_text(payload, encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", f"pre-existing {name}")
            preexisting_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(preexisting_stashes), 2)

            (relay / "baseline.txt").write_text(
                "baseline with unstaged work\n", encoding="utf-8"
            )
            (relay / "staged.txt").write_text(
                "receipt retry staged payload\n", encoding="utf-8"
            )
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text(
                "receipt retry untracked payload\n", encoding="utf-8"
            )

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "e" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000011",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0
            stash_attempts = 0

            def fail_recovery_stash_creation(args, timeout=60):
                nonlocal push_attempts, stash_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    stash_attempts += 1
                    raise RuntimeError("simulated recovery stash creation failure")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_recovery_stash_creation,
            ):
                with self.assertRaisesRegex(
                    BridgeError, "activation_receipt_stash_failed"
                ):
                    consumer._publish_receipt(receipt)

            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.splitlines(),
                preexisting_stashes,
            )
            for stash_ref, expected_payload in (
                ("stash@{0}", "second pre-existing stash payload"),
                ("stash@{1}", "first pre-existing stash payload"),
            ):
                saved = git(
                    "stash", "show", "-p", "--include-untracked", stash_ref
                ).stdout
                self.assertIn(expected_payload, saved)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                " M baseline.txt\nA  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "baseline.txt").read_text(encoding="utf-8"),
                "baseline with unstaged work\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "receipt retry staged payload\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "receipt retry untracked payload\n",
            )
            self.assertEqual(push_attempts, 1)
            self.assertEqual(stash_attempts, 1)
            self.assertIn(
                event_id,
                git("show", f"HEAD:activations/{event_id}.json").stdout,
            )
            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(remote_receipt, "")



    def test_receipt_retry_retains_completed_recovery_stash_when_wrapper_reports_failure_after_creation(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            for name, payload in (
                ("preexisting-one.txt", "first pre-existing stash payload\n"),
                ("preexisting-two.txt", "second pre-existing stash payload\n"),
            ):
                (relay / name).write_text(payload, encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", f"pre-existing {name}")
            preexisting_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(preexisting_stashes), 2)

            (relay / "baseline.txt").write_text(
                "baseline with unstaged work\n", encoding="utf-8"
            )
            (relay / "staged.txt").write_text(
                "receipt retry staged payload\n", encoding="utf-8"
            )
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text(
                "receipt retry untracked payload\n", encoding="utf-8"
            )

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "f" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000012",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0
            stash_attempts = 0

            def fail_after_recovery_stash_creation(args, timeout=60):
                nonlocal push_attempts, stash_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    stash_attempts += 1
                    result = original_run(args, timeout=timeout)
                    raise RuntimeError("simulated wrapper failure after stash creation")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_after_recovery_stash_creation,
            ):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            remaining_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(remaining_stashes, preexisting_stashes)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                " M baseline.txt\nA  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "baseline.txt").read_text(encoding="utf-8"),
                "baseline with unstaged work\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "receipt retry staged payload\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "receipt retry untracked payload\n",
            )
            self.assertEqual(push_attempts, 2)
            self.assertEqual(stash_attempts, 1)
            self.assertEqual(
                git("rev-parse", "HEAD").stdout.strip(),
                git("rev-parse", "origin/results-v2").stdout.strip(),
            )
            published = git("show", f"origin/results-v2:activations/{event_id}.json")
            self.assertEqual(json.loads(published.stdout), receipt)
            for stash_ref, expected_payload in (
                ("stash@{0}", "second pre-existing stash payload"),
                ("stash@{1}", "first pre-existing stash payload"),
            ):
                saved = git(
                    "stash", "show", "-p", "--include-untracked", stash_ref
                ).stdout
                self.assertIn(expected_payload + "\n", saved)


    def test_receipt_retry_retains_restored_recovery_stash_when_wrapper_reports_failure_after_apply(self):
        import subprocess
        import gpt_activation_consumer as consumer_module

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            for name, payload in (
                ("preexisting-one.txt", "first pre-existing stash payload\n"),
                ("preexisting-two.txt", "second pre-existing stash payload\n"),
            ):
                (relay / name).write_text(payload, encoding="utf-8")
                git("add", name)
                git("stash", "push", "--include-untracked", "-m", f"pre-existing {name}")
            preexisting_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(preexisting_stashes), 2)

            (relay / "baseline.txt").write_text(
                "baseline with unstaged work\n", encoding="utf-8"
            )
            (relay / "staged.txt").write_text(
                "receipt retry staged payload\n", encoding="utf-8"
            )
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text(
                "receipt retry untracked payload\n", encoding="utf-8"
            )

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            event_id = "f" * 32
            receipt = {
                "schema_version": 1, "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000012",
                "status": "failed",
                "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            original_run = consumer_module._run
            push_attempts = 0
            stash_attempts = 0
            apply_attempts = 0

            def fail_after_stash_apply(args, timeout=60):
                nonlocal push_attempts, stash_attempts, apply_attempts
                if len(args) > 3 and args[3] == "push":
                    push_attempts += 1
                    if push_attempts == 1:
                        raise RuntimeError("simulated initial push rejection")
                if len(args) > 4 and args[3] == "stash" and args[4] == "push":
                    stash_attempts += 1
                    return original_run(args, timeout=timeout)
                if len(args) > 4 and args[3] == "stash" and args[4] == "apply":
                    apply_attempts += 1
                    result = original_run(args, timeout=timeout)
                    raise RuntimeError("simulated wrapper failure after stash apply")
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_after_stash_apply,
            ):
                with self.assertRaisesRegex(
                    BridgeError, "activation_receipt_stash_failed"
                ):
                    consumer._publish_receipt(receipt)

            remaining_stashes = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(remaining_stashes), 3)
            self.assertEqual(remaining_stashes[1:], preexisting_stashes)
            recovery_payload = git(
                "stash", "show", "-p", "--include-untracked", "stash@{0}"
            ).stdout
            for expected_payload in (
                "baseline with unstaged work",
                "receipt retry staged payload",
                "receipt retry untracked payload",
            ):
                self.assertIn(expected_payload + "\n", recovery_payload)
            for stash_ref, expected_payload in (
                ("stash@{1}", "second pre-existing stash payload"),
                ("stash@{2}", "first pre-existing stash payload"),
            ):
                saved = git(
                    "stash", "show", "-p", "--include-untracked", stash_ref
                ).stdout
                self.assertIn(expected_payload + "\n", saved)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                " M baseline.txt\nA  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "baseline.txt").read_text(encoding="utf-8"),
                "baseline with unstaged work\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "receipt retry staged payload\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "receipt retry untracked payload\n",
            )
            self.assertEqual(push_attempts, 1)
            self.assertEqual(stash_attempts, 1)
            self.assertEqual(apply_attempts, 1)
            self.assertIn(
                event_id,
                git("show", f"HEAD:activations/{event_id}.json").stdout,
            )
            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(remote_receipt, "")



    def test_receipt_retry_publishes_on_next_attempt_without_consuming_prior_recovery_stash(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            event_id = "1" * 32
            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000013",
                "status": "failed",
                "recorded_at": "2026-12-31T20:00:00+00:00",
            }
            receipt_path = relay / "activations" / f"{event_id}.json"
            receipt_path.parent.mkdir(parents=True, exist_ok=True)
            receipt_path.write_text(
                json.dumps(receipt, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            git("add", "--", f"activations/{event_id}.json")
            git("commit", "--only", "-m", f"Record GPT activation handoff {event_id}",
                "--", f"activations/{event_id}.json")

            # Model the state left by cycle 302: work was restored after
            # stash apply, but the recovery stash was intentionally retained.
            (relay / "baseline.txt").write_text(
                "baseline with unstaged retry work\n", encoding="utf-8"
            )
            (relay / "staged.txt").write_text(
                "staged retry payload\n", encoding="utf-8"
            )
            git("add", "staged.txt")
            (relay / "untracked.txt").write_text(
                "untracked retry payload\n", encoding="utf-8"
            )
            git("stash", "push", "--include-untracked", "-m", "prior recovery stash")
            recovery_stash = git("stash", "list", "--format=%H").stdout.splitlines()
            self.assertEqual(len(recovery_stash), 1)
            git("stash", "apply", "--index", recovery_stash[0])

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            consumer._publish_receipt(receipt)

            remote_receipt = subprocess.run(
                ["git", "-C", str(relay), "ls-tree", "-r", "--name-only",
                 "origin/results-v2", "--", f"activations/{event_id}.json"],
                check=True, capture_output=True, text=True,
            ).stdout
            self.assertEqual(remote_receipt, f"activations/{event_id}.json\n")
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout.splitlines(),
                recovery_stash,
            )
            saved = git(
                "stash", "show", "-p", "--include-untracked", "stash@{0}"
            ).stdout
            for expected_payload in (
                "baseline with unstaged retry work",
                "staged retry payload",
                "untracked retry payload",
            ):
                self.assertIn(expected_payload + "\n", saved)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                " M baseline.txt\nA  staged.txt\n?? untracked.txt\n",
            )
            self.assertEqual(
                (relay / "baseline.txt").read_text(encoding="utf-8"),
                "baseline with unstaged retry work\n",
            )
            self.assertEqual(
                (relay / "staged.txt").read_text(encoding="utf-8"),
                "staged retry payload\n",
            )
            self.assertEqual(
                (relay / "untracked.txt").read_text(encoding="utf-8"),
                "untracked retry payload\n",
            )


    def test_publishing_existing_remote_receipt_is_noop_for_unrelated_local_work(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            (relay / "unstaged.txt").write_text("unstaged baseline\n", encoding="utf-8")
            git("add", "baseline.txt", "unstaged.txt")
            git("commit", "-m", "baseline")
            event_id = "2" * 32
            receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000014",
                "status": "failed",
                "recorded_at": "2026-12-31T21:00:00+00:00",
            }
            receipt_path = relay / "activations" / f"{event_id}.json"
            receipt_path.parent.mkdir(parents=True, exist_ok=True)
            receipt_path.write_text(
                json.dumps(receipt, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            git("add", "--", f"activations/{event_id}.json")
            git("commit", "-m", f"Record GPT activation handoff {event_id}")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked = relay / "baseline.txt"
            tracked.write_text("local unstaged work\n", encoding="utf-8")
            git("add", "--", "baseline.txt")
            (relay / "unstaged.txt").write_text("local unstaged work\n", encoding="utf-8")
            (relay / "untracked.txt").write_text("local untracked work\n", encoding="utf-8")
            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_remote = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            consumer._publish_receipt(receipt)

            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(), before_remote
            )
            self.assertEqual(
                git("show", "origin/results-v2:activations/" + event_id + ".json").stdout,
                receipt_path.read_text(encoding="utf-8"),
            )




    def test_receipt_conflict_preserves_all_local_work_without_stashing(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            event_id = "2" * 32
            remote_receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000014",
                "status": "failed",
                "recorded_at": "2026-12-31T21:00:00+00:00",
            }
            receipt_path = relay / "activations" / f"{event_id}.json"
            receipt_path.parent.mkdir(parents=True, exist_ok=True)
            receipt_path.write_text(
                json.dumps(remote_receipt, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            git("add", "--", f"activations/{event_id}.json")
            git("commit", "-m", f"Record GPT activation handoff {event_id}")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            (relay / "baseline.txt").write_text("staged local work\n", encoding="utf-8")
            git("add", "baseline.txt")
            (relay / "baseline.txt").write_text("unstaged local work\n", encoding="utf-8")
            (relay / "untracked.txt").write_text("untracked local work\n", encoding="utf-8")
            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_remote = git("rev-parse", "origin/results-v2").stdout.strip()

            incoming_receipt = dict(remote_receipt)
            incoming_receipt["correlation_id"] = "00000000-0000-4000-8000-000000000015"
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            with self.assertRaisesRegex(BridgeError, "activation_receipt_conflict"):
                consumer._publish_receipt(incoming_receipt)

            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(), before_remote
            )
            self.assertEqual(
                git("show", "origin/results-v2:activations/" + event_id + ".json").stdout,
                receipt_path.read_text(encoding="utf-8"),
            )



    def test_stale_remote_tracking_ref_detects_conflicting_receipt_before_local_changes(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            peer = root / "peer"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            # The relay now has a fresh tracking ref. Prepare mixed local work.
            (relay / "baseline.txt").write_text("staged local work\n", encoding="utf-8")
            git("add", "baseline.txt")
            (relay / "baseline.txt").write_text("unstaged local work\n", encoding="utf-8")
            (relay / "untracked.txt").write_text("untracked local work\n", encoding="utf-8")

            event_id = "3" * 32
            remote_receipt = {
                "schema_version": 1,
                "event_id": event_id,
                "correlation_id": "00000000-0000-4000-8000-000000000016",
                "status": "failed",
                "recorded_at": "2026-12-31T21:30:00+00:00",
            }
            subprocess.run(
                ["git", "clone", "--branch", "results-v2", str(remote), str(peer)],
                check=True, capture_output=True, text=True,
            )

            def peer_git(*args):
                return subprocess.run(
                    ["git", "-C", str(peer), *args],
                    check=True, capture_output=True, text=True,
                )

            peer_git("config", "user.name", "Concurrent writer")
            peer_git("config", "user.email", "peer@example.invalid")
            receipt_path = peer / "activations" / f"{event_id}.json"
            receipt_path.parent.mkdir(parents=True, exist_ok=True)
            receipt_path.write_text(
                json.dumps(remote_receipt, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            peer_git("add", "--", f"activations/{event_id}.json")
            peer_git("commit", "-m", "Publish conflicting receipt concurrently")
            peer_git("push", "origin", "results-v2")
            peer_head = peer_git("rev-parse", "HEAD").stdout.strip()

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_tracking = git("rev-parse", "origin/results-v2").stdout.strip()
            self.assertNotEqual(before_tracking, peer_head)

            incoming_receipt = dict(remote_receipt)
            incoming_receipt["correlation_id"] = "00000000-0000-4000-8000-000000000017"
            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            with self.assertRaisesRegex(BridgeError, "activation_receipt_conflict"):
                consumer._publish_receipt(incoming_receipt)

            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual((relay / "untracked.txt").read_text(encoding="utf-8"), "untracked local work\n")
            self.assertFalse((relay / "activations" / f"{event_id}.json").exists())
            self.assertEqual(git("rev-parse", "origin/results-v2").stdout.strip(), peer_head)
            self.assertEqual(
                git("show", f"origin/results-v2:activations/{event_id}.json").stdout,
                receipt_path.read_text(encoding="utf-8"),
            )


    def test_receipt_fetch_failure_fails_closed_before_touching_local_work(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked = relay / "baseline.txt"
            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "baseline.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_tracking = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "4" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000018",
                "status": "failed",
                "recorded_at": "2026-12-31T22:00:00+00:00",
            }
            fetch_command = [
                "git", "-C", str(relay), "fetch", "--no-tags", "origin",
                "+refs/heads/results-v2:refs/remotes/origin/results-v2",
            ]
            with patch(
                "gpt_activation_consumer._run",
                side_effect=RuntimeError("git_or_activation_command_failed"),
            ) as run:
                with self.assertRaisesRegex(BridgeError, "activation_receipt_refresh_failed"):
                    consumer._publish_receipt(receipt)
            run.assert_called_once()
            actual_fetch_command = run.call_args.args[0]
            self.assertEqual(actual_fetch_command[:2], ["git", "-C"])
            self.assertTrue(Path(actual_fetch_command[2]).samefile(relay))
            self.assertEqual(actual_fetch_command[3:], fetch_command[3:])

            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")
            self.assertFalse((relay / "activations" / f"{receipt['event_id']}.json").exists())
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(),
                before_tracking,
            )

    def test_receipt_fetch_timeout_fails_closed_before_touching_local_work(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked = relay / "baseline.txt"
            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "baseline.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_tracking = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "4" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000018",
                "status": "failed",
                "recorded_at": "2026-12-31T22:00:00+00:00",
            }
            fetch_command = [
                "git", "-C", str(relay), "fetch", "--no-tags", "origin",
                "+refs/heads/results-v2:refs/remotes/origin/results-v2",
            ]
            with patch(
                "gpt_activation_consumer._run",
                side_effect=subprocess.TimeoutExpired(fetch_command, timeout=1),
            ) as run:
                with self.assertRaisesRegex(BridgeError, "activation_receipt_refresh_failed"):
                    consumer._publish_receipt(receipt)
            run.assert_called_once()
            actual_fetch_command = run.call_args.args[0]
            self.assertEqual(actual_fetch_command[:2], ["git", "-C"])
            self.assertTrue(Path(actual_fetch_command[2]).samefile(relay))
            self.assertEqual(actual_fetch_command[3:], fetch_command[3:])

            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")
            self.assertFalse((relay / "activations" / f"{receipt['event_id']}.json").exists())
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(),
                before_tracking,
            )

    def test_receipt_lookup_timeout_fails_closed_before_touching_local_work(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "baseline.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "baseline.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked = relay / "baseline.txt"
            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "baseline.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_tracking = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "5" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000019",
                "status": "failed",
                "recorded_at": "2026-12-31T22:30:00+00:00",
            }
            original_run = subprocess.run
            attempted = []

            def timeout_lookup(args, **kwargs):
                attempted.append(list(args))
                if len(args) > 3 and args[3] == "ls-tree":
                    raise subprocess.TimeoutExpired(args, timeout=kwargs.get("timeout", 20))
                return original_run(args, **kwargs)

            with patch("gpt_activation_consumer.subprocess.run", side_effect=timeout_lookup):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_lookup_failed"):
                    consumer._publish_receipt(receipt)

            self.assertEqual(len(attempted), 2)
            self.assertEqual(attempted[0][3], "fetch")
            self.assertEqual(attempted[1][3], "ls-tree")
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")
            self.assertFalse((relay / "activations" / f"{receipt['event_id']}.json").exists())
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(),
                before_tracking,
            )


    def test_receipt_push_timeout_after_remote_acceptance_is_idempotent_on_retry(self):
        import subprocess
        import gpt_activation_consumer

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "tracked.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked = relay / "tracked.txt"
            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "6" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000020",
                "status": "failed",
                "recorded_at": "2026-12-31T23:00:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            first_pushes = []

            def push_succeeds_then_times_out(args, *, timeout=60):
                output = original_run(args, timeout=timeout)
                if len(args) > 3 and args[3] == "push":
                    first_pushes.append(list(args))
                    raise subprocess.TimeoutExpired(args, timeout=timeout)
                return output

            with patch(
                "gpt_activation_consumer._run",
                side_effect=push_succeeds_then_times_out,
            ):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)
            self.assertEqual(str(caught.exception), "activation_receipt_push_failed")

            self.assertEqual(len(first_pushes), 1)
            remote_receipt = subprocess.run(
                ["git", "--git-dir", str(remote), "show",
                 f"refs/heads/results-v2:activations/{receipt['event_id']}.json"],
                check=True, capture_output=True, text=True,
            )
            self.assertIn(receipt["event_id"], remote_receipt.stdout)
            remote_count = subprocess.run(
                ["git", "--git-dir", str(remote), "rev-list", "--count",
                 "refs/heads/results-v2"],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(remote_count.stdout.strip(), "2")

            # The first push was accepted despite the caller observing a timeout.
            # A retry must fetch and acknowledge that receipt, not create/push again.
            retry_pushes = []

            def count_retry_pushes(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=count_retry_pushes):
                consumer._publish_receipt(receipt)

            self.assertEqual(retry_pushes, [])
            self.assertEqual(
                git("rev-list", "--count", "origin/results-v2").stdout.strip(),
                "2",
            )
            self.assertEqual(
                git("show", f"origin/results-v2:activations/{receipt['event_id']}.json").stdout,
                remote_receipt.stdout,
            )
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")


    def test_receipt_push_timeout_before_remote_acceptance_retries_same_commit(self):
        import subprocess
        import gpt_activation_consumer

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "tracked.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked = relay / "tracked.txt"
            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "7" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000021",
                "status": "failed",
                "recorded_at": "2026-12-31T23:10:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            first_pushes = []

            def push_times_out_before_acceptance(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    first_pushes.append(list(args))
                    raise subprocess.TimeoutExpired(args, timeout=timeout)
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=push_times_out_before_acceptance,
            ):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)
            self.assertEqual(str(caught.exception), "activation_receipt_push_failed")

            self.assertEqual(len(first_pushes), 1)
            local_receipt_commit = git("rev-parse", "HEAD").stdout.strip()
            remote_before_retry = subprocess.run(
                ["git", "--git-dir", str(remote), "rev-list", "--count",
                 "refs/heads/results-v2"],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(remote_before_retry.stdout.strip(), "1")
            remote_receipt_before_retry = subprocess.run(
                ["git", "--git-dir", str(remote), "cat-file", "-e",
                 f"refs/heads/results-v2:activations/{receipt['event_id']}.json"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(remote_receipt_before_retry.returncode, 0)

            retry_pushes = []

            def retry_pushes_existing_commit(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=retry_pushes_existing_commit,
            ):
                consumer._publish_receipt(receipt)
            git("fetch", "origin")

            self.assertEqual(len(retry_pushes), 1)
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), local_receipt_commit)
            self.assertEqual(
                git("rev-list", "--count", "origin/results-v2").stdout.strip(),
                "2",
            )
            published = git(
                "show", f"origin/results-v2:activations/{receipt['event_id']}.json"
            )
            self.assertIn(receipt["event_id"], published.stdout)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")


    def test_receipt_push_accepted_after_rebase_timeout_is_acknowledged(self):
        import subprocess
        import gpt_activation_consumer

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            peer = root / "peer"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "tracked.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")

            subprocess.run(
                ["git", "clone", "--branch", "results-v2", str(remote), str(peer)],
                check=True, capture_output=True, text=True,
            )

            def peer_git(*args):
                return subprocess.run(
                    ["git", "-C", str(peer), *args],
                    check=True, capture_output=True, text=True,
                )

            peer_git("config", "user.name", "Concurrent writer")
            peer_git("config", "user.email", "peer@example.invalid")
            (peer / "remote.txt").write_text("concurrent remote commit\n", encoding="utf-8")
            peer_git("add", "remote.txt")
            peer_git("commit", "-m", "concurrent remote advance")
            peer_git("push", "origin", "results-v2")
            peer_head = peer_git("rev-parse", "HEAD").stdout.strip()

            tracked = relay / "tracked.txt"
            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "8" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000022",
                "status": "failed",
                "recorded_at": "2026-12-31T23:20:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = []

            def timeout_second_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    push_attempts.append(list(args))
                    result = original_run(args, timeout=timeout)
                    if len(push_attempts) == 2:
                        # The recovery push reached the remote, but its caller
                        # observed a timeout after the remote accepted it.
                        raise subprocess.TimeoutExpired(args, timeout=timeout)
                    return result
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=timeout_second_push,
            ):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)
            self.assertEqual(str(caught.exception), "activation_receipt_push_failed")

            # The first push really failed because the peer advanced the remote.
            # Recovery rebased the receipt commit, restored the user's work, and
            # the second push was accepted remotely before the caller observed a timeout.
            self.assertEqual(len(push_attempts), 2)
            local_receipt_commit = git("rev-parse", "HEAD").stdout.strip()
            self.assertEqual(git("rev-parse", "HEAD^").stdout.strip(), peer_head)
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout,
                before_stashes,
            )
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")

            remote_before_retry = subprocess.run(
                ["git", "--git-dir", str(remote), "rev-list", "--count",
                 "refs/heads/results-v2"],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(remote_before_retry.stdout.strip(), "3")
            remote_receipt = subprocess.run(
                ["git", "--git-dir", str(remote), "show",
                 f"refs/heads/results-v2:activations/{receipt['event_id']}.json"],
                check=True, capture_output=True, text=True,
            )
            self.assertIn(receipt["event_id"], remote_receipt.stdout)

            retry_pushes = []

            def retry_existing_commit(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=retry_existing_commit,
            ):
                consumer._publish_receipt(receipt)
            git("fetch", "origin")

            self.assertEqual(retry_pushes, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), local_receipt_commit)
            self.assertEqual(
                git("rev-list", "--count", "origin/results-v2").stdout.strip(),
                "3",
            )
            published = git(
                "show", f"origin/results-v2:activations/{receipt['event_id']}.json"
            )
            self.assertIn(receipt["event_id"], published.stdout)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")


    def test_retry_fetch_timeout_after_accepted_receipt_preserves_state_and_later_acknowledges(self):
        import subprocess
        import gpt_activation_consumer

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            peer = root / "peer"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "tracked.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")

            subprocess.run(
                ["git", "clone", "--branch", "results-v2", str(remote), str(peer)],
                check=True, capture_output=True, text=True,
            )

            def peer_git(*args):
                return subprocess.run(
                    ["git", "-C", str(peer), *args],
                    check=True, capture_output=True, text=True,
                )

            peer_git("config", "user.name", "Concurrent writer")
            peer_git("config", "user.email", "peer@example.invalid")
            (peer / "remote.txt").write_text("concurrent remote commit\n", encoding="utf-8")
            peer_git("add", "remote.txt")
            peer_git("commit", "-m", "concurrent remote advance")
            peer_git("push", "origin", "results-v2")
            peer_head = peer_git("rev-parse", "HEAD").stdout.strip()

            tracked = relay / "tracked.txt"
            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "8" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000022",
                "status": "failed",
                "recorded_at": "2026-12-31T23:20:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = []

            def timeout_second_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    push_attempts.append(list(args))
                    result = original_run(args, timeout=timeout)
                    if len(push_attempts) == 2:
                        # The recovery push reached the remote, but its caller
                        # observed a timeout after the remote accepted it.
                        raise subprocess.TimeoutExpired(args, timeout=timeout)
                    return result
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=timeout_second_push,
            ):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)
            self.assertEqual(str(caught.exception), "activation_receipt_push_failed")

            # The first push really failed because the peer advanced the remote.
            # Recovery rebased the receipt commit, restored the user's work, and
            # the second push was accepted remotely before the caller observed a timeout.
            self.assertEqual(len(push_attempts), 2)
            local_receipt_commit = git("rev-parse", "HEAD").stdout.strip()
            self.assertEqual(git("rev-parse", "HEAD^").stdout.strip(), peer_head)
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout,
                before_stashes,
            )
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")

            remote_before_retry = subprocess.run(
                ["git", "--git-dir", str(remote), "rev-list", "--count",
                 "refs/heads/results-v2"],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(remote_before_retry.stdout.strip(), "3")
            remote_receipt = subprocess.run(
                ["git", "--git-dir", str(remote), "show",
                 f"refs/heads/results-v2:activations/{receipt['event_id']}.json"],
                check=True, capture_output=True, text=True,
            )
            self.assertIn(receipt["event_id"], remote_receipt.stdout)

            retry_fetches = []
            retry_pushes = []

            def timeout_retry_fetch(args, *, timeout=60):
                if len(args) > 3 and args[3] == "fetch":
                    retry_fetches.append(list(args))
                    raise subprocess.TimeoutExpired(args, timeout=timeout)
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=timeout_retry_fetch,
            ):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_refresh_failed"):
                    consumer._publish_receipt(receipt)

            # The remote already owns the receipt. A timeout while refreshing
            # the retry's remote-tracking ref must fail closed without pushing,
            # committing, or disturbing unrelated local work.
            self.assertEqual(len(retry_fetches), 1)
            self.assertEqual(retry_pushes, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), local_receipt_commit)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")

            def retry_existing_commit(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=retry_existing_commit,
            ):
                consumer._publish_receipt(receipt)
            git("fetch", "origin")

            self.assertEqual(retry_pushes, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), local_receipt_commit)
            self.assertEqual(
                git("rev-list", "--count", "origin/results-v2").stdout.strip(),
                "3",
            )
            published = git(
                "show", f"origin/results-v2:activations/{receipt['event_id']}.json"
            )
            self.assertIn(receipt["event_id"], published.stdout)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")



    def test_retry_fetch_command_failure_after_accepted_receipt_preserves_state_and_later_acknowledges(self):
        import subprocess
        import gpt_activation_consumer

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            peer = root / "peer"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            (relay / "tracked.txt").write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")

            subprocess.run(
                ["git", "clone", "--branch", "results-v2", str(remote), str(peer)],
                check=True, capture_output=True, text=True,
            )

            def peer_git(*args):
                return subprocess.run(
                    ["git", "-C", str(peer), *args],
                    check=True, capture_output=True, text=True,
                )

            peer_git("config", "user.name", "Concurrent writer")
            peer_git("config", "user.email", "peer@example.invalid")
            (peer / "remote.txt").write_text("concurrent remote commit\n", encoding="utf-8")
            peer_git("add", "remote.txt")
            peer_git("commit", "-m", "concurrent remote advance")
            peer_git("push", "origin", "results-v2")
            peer_head = peer_git("rev-parse", "HEAD").stdout.strip()

            tracked = relay / "tracked.txt"
            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "8" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000022",
                "status": "failed",
                "recorded_at": "2026-12-31T23:20:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            push_attempts = []

            def timeout_second_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    push_attempts.append(list(args))
                    result = original_run(args, timeout=timeout)
                    if len(push_attempts) == 2:
                        # The recovery push reached the remote, but its caller
                        # observed a timeout after the remote accepted it.
                        raise subprocess.TimeoutExpired(args, timeout=timeout)
                    return result
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=timeout_second_push,
            ):
                with self.assertRaises(BridgeError) as caught:
                    consumer._publish_receipt(receipt)
            self.assertEqual(str(caught.exception), "activation_receipt_push_failed")

            # The first push really failed because the peer advanced the remote.
            # Recovery rebased the receipt commit, restored the user's work, and
            # the second push was accepted remotely before the caller observed a timeout.
            self.assertEqual(len(push_attempts), 2)
            local_receipt_commit = git("rev-parse", "HEAD").stdout.strip()
            self.assertEqual(git("rev-parse", "HEAD^").stdout.strip(), peer_head)
            self.assertEqual(
                git("stash", "list", "--format=%H").stdout,
                before_stashes,
            )
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")

            remote_before_retry = subprocess.run(
                ["git", "--git-dir", str(remote), "rev-list", "--count",
                 "refs/heads/results-v2"],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(remote_before_retry.stdout.strip(), "3")
            remote_receipt = subprocess.run(
                ["git", "--git-dir", str(remote), "show",
                 f"refs/heads/results-v2:activations/{receipt['event_id']}.json"],
                check=True, capture_output=True, text=True,
            )
            self.assertIn(receipt["event_id"], remote_receipt.stdout)

            retry_fetches = []
            retry_pushes = []

            def fail_retry_fetch(args, *, timeout=60):
                if len(args) > 3 and args[3] == "fetch":
                    retry_fetches.append(list(args))
                    raise RuntimeError("git_or_activation_command_failed")
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=fail_retry_fetch,
            ):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_refresh_failed"):
                    consumer._publish_receipt(receipt)

            # The remote already owns the receipt. A timeout while refreshing
            # the retry's remote-tracking ref must fail closed without pushing,
            # committing, or disturbing unrelated local work.
            self.assertEqual(len(retry_fetches), 1)
            self.assertEqual(retry_pushes, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), local_receipt_commit)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")

            def retry_existing_commit(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    retry_pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=retry_existing_commit,
            ):
                consumer._publish_receipt(receipt)
            git("fetch", "origin")

            self.assertEqual(retry_pushes, [])
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), local_receipt_commit)
            self.assertEqual(
                git("rev-list", "--count", "origin/results-v2").stdout.strip(),
                "3",
            )
            published = git(
                "show", f"origin/results-v2:activations/{receipt['event_id']}.json"
            )
            self.assertIn(receipt["event_id"], published.stdout)
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")


    def test_receipt_lookup_command_failure_fails_closed_before_touching_local_work(self):
        import subprocess

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            tracked = relay / "tracked.txt"
            tracked.write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_tracking = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "9" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000023",
                "status": "failed",
                "recorded_at": "2027-01-01T00:10:00+00:00",
            }
            original_run = subprocess.run
            attempted = []

            def fail_lookup(args, **kwargs):
                attempted.append(list(args))
                if len(args) > 3 and args[3] == "ls-tree":
                    return subprocess.CompletedProcess(
                        args, 128, stdout="", stderr="simulated receipt lookup failure",
                    )
                return original_run(args, **kwargs)

            with patch("gpt_activation_consumer.subprocess.run", side_effect=fail_lookup):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_lookup_failed"):
                    consumer._publish_receipt(receipt)

            self.assertEqual(len(attempted), 2)
            self.assertEqual(attempted[0][3], "fetch")
            self.assertEqual(attempted[1][3], "ls-tree")
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(tracked.read_text(encoding="utf-8"), "unstaged local work\n")
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")
            self.assertFalse((relay / "activations" / f"{receipt['event_id']}.json").exists())
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(),
                before_tracking,
            )


    def test_receipt_stage_command_failure_preserves_work_and_retry_publishes_once(self):
        import subprocess
        import gpt_activation_consumer

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            tracked = relay / "tracked.txt"
            tracked.write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_tracking = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "a" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000024",
                "status": "failed",
                "recorded_at": "2027-01-01T00:20:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            attempted = []
            pushes = []

            def fail_add(args, *, timeout=60):
                attempted.append(list(args))
                if len(args) > 3 and args[3] == "add":
                    raise RuntimeError("git_or_activation_command_failed")
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=fail_add):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_stage_failed"):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            receipt_path = relay / relative
            self.assertTrue(receipt_path.is_file())
            self.assertEqual(json.loads(receipt_path.read_text(encoding="utf-8"))["event_id"], receipt["event_id"])
            self.assertEqual([args[3] for args in attempted], ["fetch", "add"])
            self.assertEqual(pushes, [])
            after_failure = git("status", "--porcelain", "--untracked-files=all").stdout
            self.assertEqual(
                set(after_failure.splitlines()),
                set(before_status.splitlines()) | {f"?? {relative}"},
            )
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(git("rev-parse", "origin/results-v2").stdout.strip(), before_tracking)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")

            def count_retry_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=count_retry_push):
                consumer._publish_receipt(receipt)
            git("fetch", "origin")

            self.assertEqual(len(pushes), 1)
            self.assertEqual(git("rev-parse", "HEAD^").stdout.strip(), before_head)
            self.assertEqual(git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2")
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout)["event_id"], receipt["event_id"])
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")



    def test_receipt_commit_command_failure_preserves_work_and_retry_publishes_once(self):
        import subprocess
        import gpt_activation_consumer

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            tracked = relay / "tracked.txt"
            tracked.write_text("baseline\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked.write_text("staged local work\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\n", encoding="utf-8")

            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_staged = git("diff", "--cached", "--binary").stdout
            before_tracked_staged = git("diff", "--cached", "--binary", "--", "tracked.txt").stdout
            before_unrelated_staged = git("diff", "--cached", "--binary", "--", "unrelated.txt").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_tracking = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "b" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000025",
                "status": "failed",
                "recorded_at": "2027-01-01T00:30:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            attempted = []
            pushes = []

            def fail_commit(args, *, timeout=60):
                attempted.append(list(args))
                if len(args) > 3 and args[3] == "commit":
                    raise RuntimeError("git_or_activation_command_failed")
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=fail_commit):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_commit_failed"):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            receipt_path = relay / relative
            self.assertTrue(receipt_path.is_file())
            self.assertEqual(
                json.loads(receipt_path.read_text(encoding="utf-8"))["event_id"],
                receipt["event_id"],
            )
            self.assertEqual([args[3] for args in attempted], ["fetch", "add", "commit"])
            self.assertEqual(pushes, [])
            after_failure = git("status", "--porcelain", "--untracked-files=all").stdout
            self.assertEqual(
                set(after_failure.splitlines()),
                set(before_status.splitlines()) | {f"A  {relative}"},
            )
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), before_head)
            self.assertIn(relative, git("diff", "--cached", "--name-only").stdout.splitlines())
            self.assertTrue(git("diff", "--cached", "--binary", "--", relative).stdout)
            self.assertEqual(
                git("diff", "--cached", "--binary", "--", "tracked.txt").stdout,
                before_tracked_staged,
            )
            self.assertEqual(
                git("diff", "--cached", "--binary", "--", "unrelated.txt").stdout,
                before_unrelated_staged,
            )
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(git("rev-parse", "origin/results-v2").stdout.strip(), before_tracking)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")

            def count_retry_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=count_retry_push):
                consumer._publish_receipt(receipt)
            git("fetch", "origin")

            self.assertEqual(len(pushes), 1)
            self.assertEqual(git("rev-parse", "HEAD^").stdout.strip(), before_head)
            self.assertEqual(git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2")
            published = git("show", f"origin/results-v2:{relative}")
            self.assertEqual(json.loads(published.stdout)["event_id"], receipt["event_id"])
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\n")


    def test_receipt_commit_succeeds_but_reports_error_then_retry_pushes_once(self):
        import subprocess
        import gpt_activation_consumer

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay = root / "relay"
            remote = root / "remote.git"
            script = root / "activate.ps1"
            script.write_text("# test double", encoding="utf-8")
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["git", "init", str(relay)],
                check=True, capture_output=True, text=True,
            )

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(relay), *args],
                    check=True, capture_output=True, text=True,
                )

            git("config", "user.name", "EVA test")
            git("config", "user.email", "eva-test@example.invalid")
            git("checkout", "-b", "results-v2")
            git("remote", "add", "origin", str(remote))
            tracked = relay / "tracked.txt"
            tracked.write_text("baseline\\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("commit", "-m", "baseline")
            git("push", "-u", "origin", "results-v2")
            git("fetch", "origin")

            tracked.write_text("staged local work\\n", encoding="utf-8")
            git("add", "tracked.txt")
            tracked.write_text("unstaged local work\\n", encoding="utf-8")
            unrelated = relay / "unrelated.txt"
            unrelated.write_text("staged unrelated work\\n", encoding="utf-8")
            git("add", "unrelated.txt")
            untracked = relay / "untracked.txt"
            untracked.write_text("untracked local work\\n", encoding="utf-8")

            before_head = git("rev-parse", "HEAD").stdout.strip()
            before_status = git("status", "--porcelain", "--untracked-files=all").stdout
            before_staged = git("diff", "--cached", "--binary").stdout
            before_unstaged = git("diff", "--binary").stdout
            before_stashes = git("stash", "list", "--format=%H").stdout
            before_tracking = git("rev-parse", "origin/results-v2").stdout.strip()

            consumer = ActivationConsumer(
                relay_repo=relay, state_file=root / "state.json",
                prompt_file=root / "prompt.txt", activation_script=script,
                result_branch="results-v2",
            )
            receipt = {
                "schema_version": 1,
                "event_id": "c" * 32,
                "correlation_id": "00000000-0000-4000-8000-000000000026",
                "status": "failed",
                "recorded_at": "2027-01-01T00:40:00+00:00",
            }
            original_run = gpt_activation_consumer._run
            pushes = []
            commit_calls = []

            def commit_then_report_error(args, *, timeout=60):
                if len(args) > 3 and args[3] == "commit":
                    commit_calls.append(list(args))
                    original_run(args, timeout=timeout)
                    raise RuntimeError("git_or_activation_command_failed")
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch(
                "gpt_activation_consumer._run",
                side_effect=commit_then_report_error,
            ):
                with self.assertRaisesRegex(BridgeError, "activation_receipt_commit_failed"):
                    consumer._publish_receipt(receipt)

            relative = f"activations/{receipt['event_id']}.json"
            local_head = git("rev-parse", "HEAD").stdout.strip()
            self.assertNotEqual(local_head, before_head)
            self.assertEqual(git("rev-parse", "HEAD^").stdout.strip(), before_head)
            self.assertEqual(len(commit_calls), 1)
            self.assertEqual(pushes, [])
            self.assertEqual(
                json.loads(git("show", f"HEAD:{relative}").stdout)["event_id"],
                receipt["event_id"],
            )
            self.assertEqual(
                git("rev-parse", "origin/results-v2").stdout.strip(),
                before_tracking,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\\n")

            def count_retry_push(args, *, timeout=60):
                if len(args) > 3 and args[3] == "push":
                    pushes.append(list(args))
                return original_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=count_retry_push):
                consumer._publish_receipt(receipt)

            git("fetch", "origin")
            self.assertEqual(len(pushes), 1)
            self.assertEqual(git("rev-parse", "HEAD").stdout.strip(), local_head)
            self.assertEqual(git("rev-list", "--count", "origin/results-v2").stdout.strip(), "2")
            self.assertEqual(
                json.loads(git("show", f"origin/results-v2:{relative}").stdout)["event_id"],
                receipt["event_id"],
            )
            self.assertEqual(
                git("status", "--porcelain", "--untracked-files=all").stdout,
                before_status,
            )
            self.assertEqual(git("diff", "--cached", "--binary").stdout, before_staged)
            self.assertEqual(git("diff", "--binary").stdout, before_unstaged)
            self.assertEqual(git("stash", "list", "--format=%H").stdout, before_stashes)
            self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked local work\\n")

if __name__ == "__main__":
    unittest.main()
