"""Unit tests for the OKX historical metadata-only probe."""
from pathlib import Path
import unittest
from urllib.parse import parse_qs, urlparse

import okx_historical_metadata_probe as probe


class MetadataProbeTests(unittest.TestCase):
    def test_pull_request_validation_never_runs_the_network_probe(self):
        workflow_path = (
            Path(__file__).resolve().parents[1]
            / ".github"
            / "workflows"
            / "project2-okx-historical-metadata-probe-cycle281.yml"
        )
        workflow = workflow_path.read_text(encoding="utf-8")
        metadata_gate = "if: ${{ github.event_name == 'workflow_dispatch' && inputs.run_metadata_probe }}"
        self.assertIn("pull_request:", workflow)
        self.assertIn("workflow_dispatch:", workflow)
        self.assertNotIn("\n  push:", workflow)
        self.assertIn("default: false", workflow)
        self.assertEqual(workflow.count(metadata_gate), 1)
        artifact_gate = "if: ${{ github.event_name == 'workflow_dispatch' && inputs.run_metadata_probe && hashFiles("
        self.assertEqual(workflow.count(artifact_gate), 1)

        # Verify that each condition protects its own exact workflow step.
        # Merely finding both condition strings somewhere in the file is not
        # enough: a future edit could accidentally move a gate to another step.
        def step_body(name):
            header = f"      - name: {name}\n"
            self.assertEqual(workflow.count(header), 1)
            start = workflow.index(header) + len(header)
            end = workflow.find("\n      - name: ", start)
            return workflow[start:] if end == -1 else workflow[start:end]

        metadata_step = step_body("Query public archive metadata only")
        self.assertIn(f"        {metadata_gate}", metadata_step)
        metadata_command = "run: python okx_historical_metadata_probe.py --output okx-historical-metadata-probe.json"
        self.assertIn(f"        {metadata_command}", metadata_step)
        self.assertEqual(workflow.count(metadata_command), 1)

        artifact_step = step_body("Upload metadata report only")
        self.assertIn(f"        {artifact_gate}", artifact_step)
        self.assertIn("        uses: actions/upload-artifact@v4", artifact_step)
        self.assertEqual(workflow.count("uses: actions/upload-artifact@v4"), 1)

        # The file whose existence is checked must be the exact file uploaded.
        artifact_path = "project-2-crypto-trading/okx-historical-metadata-probe.json"
        self.assertIn(f"hashFiles('{artifact_path}') != ''", artifact_step)
        self.assertIn(f"          path: {artifact_path}", artifact_step)
        self.assertEqual(workflow.count(f"path: {artifact_path}"), 1)

    def test_fetch_payload_rejects_duplicate_json_keys_at_any_object_depth(self):
        class Response:
            def __init__(self, raw):
                self.raw = raw
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                return self.raw[:limit]

        cases = (
            b'{"code":"0","data":[],"data":[]}',
            b'{"code":"0","data":[{"details":[],"details":[]}]}',
        )
        for raw in cases:
            with self.subTest(raw=raw):
                def opener(request, timeout):
                    return Response(raw)

                with self.assertRaisesRegex(ValueError, "^metadata_response_invalid$"):
                    probe.fetch_payload(
                        5,
                        "2026-12-26",
                        "2026-12-26",
                        opener=opener,
                    )

    def test_fetch_payload_rejects_invalid_utf8_and_oversized_responses(self):
        class Response:
            def __init__(self, raw):
                self.raw = raw
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                self.limit = limit
                return self.raw[:limit]

        cases = (
            (b'{"code":"0","data":[]}' + bytes([0xff]), "metadata_response_invalid"),
            (b"x" * 1_000_001, "metadata_response_too_large"),
        )
        for raw, expected_error in cases:
            with self.subTest(expected_error=expected_error):
                def opener(request, timeout):
                    return Response(raw)

                with self.assertRaisesRegex(ValueError, "^" + expected_error + "$"):
                    probe.fetch_payload(
                        5,
                        "2026-12-26",
                        "2026-12-26",
                        opener=opener,
                    )

    def test_fetch_payload_accepts_exact_maximum_response_size(self):
        valid = b'{"code":"0","data":[]}'
        raw = valid + (b" " * (1_000_000 - len(valid)))

        class Response:
            def __init__(self):
                self.limit = None
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                self.limit = limit
                return raw[:limit]

        response = Response()
        payload = probe.fetch_payload(
            5,
            "2026-12-26",
            "2026-12-26",
            opener=lambda request, timeout: response,
        )
        self.assertEqual(len(raw), 1_000_000)
        self.assertEqual(response.limit, 1_000_001)
        self.assertEqual(payload, {"code": "0", "data": []})

    def test_fetch_payload_normalizes_excessively_nested_json(self):
        # A small response can still exceed the JSON decoder's nesting depth.
        # It must fail closed through the same stable parser error, not leak
        # RecursionError or a traceback to the CLI.
        depth = 10_000
        raw = b'{"code":"0","data":[' + (b"[" * depth) + b"0" + (b"]" * depth) + b"]}"

        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                self.limit = limit
                return raw[:limit]

        response = Response()
        with self.assertRaisesRegex(ValueError, "^metadata_response_invalid$"):
            probe.fetch_payload(
                5,
                "2026-12-26",
                "2026-12-26",
                opener=lambda request, timeout: response,
            )
        self.assertLess(len(raw), 1_000_000)
        self.assertEqual(response.limit, 1_000_001)

    def test_fetch_payload_rejects_nonstandard_json_numeric_constants(self):
        class Response:
            def __init__(self, raw):
                self.raw = raw
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                self.limit = limit
                return self.raw[:limit]

        cases = (
            b'{"code":"0","data":[NaN]}',
            b'{"code":"0","data":[Infinity]}',
            b'{"code":"0","data":[-Infinity]}',
            b'{"code":"0","data":[{"nested":{"value":NaN}}]}',
        )
        for raw in cases:
            with self.subTest(raw=raw):
                response = Response(raw)
                with self.assertRaisesRegex(ValueError, "^metadata_response_invalid$"):
                    probe.fetch_payload(
                        5,
                        "2026-12-26",
                        "2026-12-26",
                        opener=lambda request, timeout: response,
                    )
                self.assertEqual(response.limit, 1_000_001)

    def test_module_queries_use_documented_timezone_boundaries(self):
        trade = probe.build_query(1, "2026-12-26", "2026-12-29")
        book = probe.build_query(5, "2026-12-26", "2026-12-29")
        self.assertEqual(trade["begin"], "1798214400000")
        self.assertEqual(book["begin"], "1798243200000")
        self.assertEqual(trade["instFamilyList"], "BTC-USDT,SOL-USDT")
        self.assertEqual(book["module"], "5")

    def test_listing_maps_exact_cells_and_keeps_missing_cells_explicit(self):
        payload = {
            "code": "0",
            "data": [{
                "details": [{
                    "instType": "SWAP",
                    "instFamily": "BTC-USDT",
                    "groupDetails": [
                        {"filename": "BTC-USDT-SWAP-trades-2026-12-26.zip", "sizeMB": "1.25"},
                        {"filename": "BTC-USDT-SWAP-trades-2026-12-27.zip", "sizeMB": "1.50"},
                    ],
                }, {
                    "instType": "SWAP",
                    "instFamily": "SOL-USDT",
                    "groupDetails": [
                        {"filename": "SOL-USDT-SWAP-trades-2026-12-26.zip", "sizeMB": "0.75"},
                    ],
                }],
            }],
        }
        result = probe.collect_listing(1, payload, "2026-12-26", "2026-12-27")
        self.assertEqual(len(result["files"]), 3)
        self.assertEqual(
            set((item["family"], item["date"]) for item in result["missing_cells"]),
            {("SOL-USDT", "2026-12-27")},
        )
        self.assertFalse(result["coverage_complete"])

    def test_unparseable_filename_is_not_silently_counted_as_coverage(self):
        payload = {"code": "0", "data": [{"details": [{
            "instType": "SWAP", "instFamily": "BTC-USDT",
            "groupDetails": [{"filename": "unexpected-name.zip", "sizeMB": "2"}],
        }]}]}
        result = probe.collect_listing(5, payload, "2026-12-26", "2026-12-26")
        self.assertEqual(len(result["unparsed_date_records"]), 1)
        self.assertEqual(len(result["missing_cells"]), 2)
        self.assertFalse(result["coverage_complete"])

    def test_module5_tar_gz_filename_date_is_parsed_without_timestamp_fallback(self):
        lower = {"filename": "BTC-USDT-SWAP-books-2026-12-26.tar.gz", "sizeMB": "1.0"}
        upper = {"filename": "SOL-USDT-SWAP-books-2026-12-29.TAR.GZ", "sizeMB": "2.0"}
        self.assertEqual(probe._file_date(lower, 5), "2026-12-26")
        self.assertEqual(probe._file_date(upper, 5), "2026-12-29")

    def test_archive_suffix_is_module_specific_and_wrong_suffix_fails_closed(self):
        module1_wrong = {
            "filename": "BTC-USDT-SWAP-books-2026-12-26.tar.gz",
            "dateTs": "1798329600000",
        }
        module5_wrong = {
            "filename": "BTC-USDT-SWAP-trades-2026-12-26.zip",
            "dateTs": "1798329600000",
        }
        self.assertIsNone(probe._file_date(module1_wrong, 1))
        self.assertIsNone(probe._file_date(module5_wrong, 5))
        self.assertEqual(probe._file_date({"filename": "BTC-USDT-SWAP-trades-2026-12-26.zip"}, 1), "2026-12-26")
        self.assertEqual(probe._file_date({"filename": "BTC-USDT-SWAP-books-2026-12-26.tar.gz"}, 5), "2026-12-26")

    def test_filename_and_datets_must_agree_in_module_specific_timezone(self):
        # OKX interprets module-1 dateTs in UTC+8 and module-5 dateTs in UTC.
        # Both values below represent the named 2026-12-26 archive date.
        module1 = {
            "filename": "BTC-USDT-SWAP-trades-2026-12-26.zip",
            "dateTs": "1798214400000",
        }
        module5 = {
            "filename": "BTC-USDT-SWAP-books-2026-12-26.tar.gz",
            "dateTs": "1798243200000",
        }
        self.assertEqual(probe._file_date(module1, 1), "2026-12-26")
        self.assertEqual(probe._file_date(module5, 5), "2026-12-26")

        # A valid filename must not override a contradictory date timestamp.
        module1["dateTs"] = "1798300800000"  # 2026-12-27 in UTC+8
        module5["dateTs"] = "1798329600000"  # 2026-12-27 in UTC
        self.assertIsNone(probe._file_date(module1, 1))
        self.assertIsNone(probe._file_date(module5, 5))

    def test_invalid_present_datets_cannot_be_hidden_by_valid_filename(self):
        filename = "BTC-USDT-SWAP-trades-2026-12-26.zip"
        for timestamp in (None, True, "١٧٩٨٢١٤٤٠٠٠٠٠", "9" * (probe._MAX_JSON_INTEGER_DIGITS + 1)):
            with self.subTest(timestamp=timestamp if len(str(timestamp)) < 40 else "oversized"):
                self.assertIsNone(probe._file_date(
                    {"filename": filename, "dateTs": timestamp}, 1
                ))

    def test_all_present_timestamp_aliases_must_agree(self):
        filename = "BTC-USDT-SWAP-trades-2026-12-26.zip"
        agreeing = {
            "filename": filename,
            "dateTs": "1798214400000",
            "dataTs": 1798214400000,
        }
        self.assertEqual(probe._file_date(agreeing, 1), "2026-12-26")

        conflicting = dict(agreeing, dataTs=1798300800000)
        self.assertIsNone(probe._file_date(conflicting, 1))

        invalid_legacy_alias = dict(agreeing, dataTs=None)
        self.assertIsNone(probe._file_date(invalid_legacy_alias, 1))

        invalid_current_alias = dict(agreeing, dateTs="١٧٩٨٢١٤٤٠٠٠٠٠")
        self.assertIsNone(probe._file_date(invalid_current_alias, 1))

        # Alias agreement is required even when no filename is supplied.
        self.assertIsNone(probe._file_date({
            "dateTs": "1798214400000",
            "dataTs": "1798300800000",
        }, 1))

    def test_timestamp_aliases_compare_module_local_days_not_exact_instants(self):
        cases = (
            (
                1,
                "BTC-USDT-SWAP-trades-2026-12-26.zip",
                1798214400000,  # 2026-12-26 00:00:00 UTC+8
                1798300799000,  # 2026-12-26 23:59:59 UTC+8
            ),
            (
                5,
                "BTC-USDT-SWAP-books-2026-12-26.tar.gz",
                1798243200000,  # 2026-12-26 00:00:00 UTC
                1798329599000,  # 2026-12-26 23:59:59 UTC
            ),
        )
        for module, filename, current_alias, legacy_alias in cases:
            with self.subTest(module=module):
                same_day = {
                    "filename": filename,
                    "dateTs": current_alias,
                    "dataTs": legacy_alias,
                }
                self.assertEqual(probe._file_date(same_day, module), "2026-12-26")

                next_day_conflict = dict(
                    same_day,
                    dataTs=1798329600000 if module == 5 else 1798300800000,
                )
                self.assertIsNone(probe._file_date(next_day_conflict, module))

    def test_timestamp_only_fallback_remains_supported(self):
        # Keep compatibility with metadata records that omit a filename.
        self.assertEqual(
            probe._file_date({"dateTs": "1798214400000"}, 1),
            "2026-12-26",
        )
        self.assertEqual(
            probe._file_date({"dataTs": 1798243200000}, 5),
            "2026-12-26",
        )

    def test_missing_instrument_type_is_not_assumed_to_be_swap(self):
        payload = {"code": "0", "data": [{"details": [{
            "instFamily": "BTC-USDT",
            "groupDetails": [{"filename": "BTC-USDT-SWAP-books-2026-12-26.tar.gz", "sizeMB": "1.0"}],
        }]}]}
        result = probe.collect_listing(5, payload, "2026-12-26", "2026-12-26")
        self.assertEqual(result["files"], [])
        self.assertEqual(len(result["missing_cells"]), 2)
        self.assertFalse(result["coverage_complete"])

    def test_invalid_module_and_date_ranges_fail_closed(self):
        with self.assertRaises(ValueError):
            probe.build_query(4, "2026-12-26", "2026-12-26")
        with self.assertRaises(ValueError):
            probe.build_query(5, "2026-12-29", "2026-12-26")

    def test_fetch_payload_uses_only_metadata_endpoint_and_validates_response(self):
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                self.limit = limit
                return b'{"code":"0","data":[]}'

        seen = {}
        def opener(request, timeout):
            seen["url"] = request.full_url
            seen["timeout"] = timeout
            return Response()

        payload = probe.fetch_payload(5, "2026-12-26", "2026-12-26", opener=opener)
        query = parse_qs(urlparse(seen["url"]).query)
        self.assertEqual(urlparse(seen["url"]).path, "/api/v5/public/market-data-history")
        self.assertEqual(query["module"], ["5"])
        self.assertEqual(query["instType"], ["SWAP"])
        self.assertEqual(query["dateAggrType"], ["daily"])
        self.assertEqual(payload["data"], [])
        self.assertEqual(seen["timeout"], 30)



    def test_fetch_payload_rejects_json_float_overflow(self):
        cases = (
            b'{"code":"0","data":[1e9999]}',
            b'{"code":"0","data":[-1e9999]}',
            b'{"code":"0","data":[{"nested":{"value":1e9999}}]}',
        )
        for raw in cases:
            with self.subTest(raw=raw):
                class Response:
                    def __enter__(self):
                        return self
                    def __exit__(self, *args):
                        return False
                    def read(self, limit):
                        self.limit = limit
                        return raw[:limit]

                response = Response()
                with self.assertRaisesRegex(ValueError, "^metadata_response_invalid$"):
                    probe.fetch_payload(
                        5,
                        "2026-12-26",
                        "2026-12-26",
                        opener=lambda request, timeout: response,
                    )
                self.assertEqual(response.limit, 1_000_001)


    def test_fetch_payload_rejects_oversized_json_integer_tokens(self):
        # Keep integer token limits deterministic on Python versions both with
        # and without the standard library's process-wide digit guard.
        oversized = b"9" * 4_301
        cases = (
            b'{"code":"0","data":[' + oversized + b"]}",
            b'{"code":"0","data":[' + b"-" + oversized + b"]}",
            b'{"code":"0","data":[{"nested":{"value":' + oversized + b"}}]}",
        )

        class Response:
            def __init__(self, raw):
                self.raw = raw
                self.limit = None
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                self.limit = limit
                return self.raw[:limit]

        for raw in cases:
            with self.subTest(length=len(raw)):
                response = Response(raw)
                with self.assertRaisesRegex(ValueError, "^metadata_response_invalid$"):
                    probe.fetch_payload(
                        5,
                        "2026-12-26",
                        "2026-12-26",
                        opener=lambda request, timeout: response,
                    )
                self.assertEqual(response.limit, 1_000_001)



    def test_fetch_payload_accepts_exact_json_integer_digit_limit(self):
        # The configured 4,300-digit ceiling is inclusive and must remain
        # deterministic on every supported Python version.
        boundary = b"9" * 4_300
        raw = b'{"code":"0","data":[' + boundary + b"]}"

        class Response:
            def __init__(self):
                self.limit = None
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                self.limit = limit
                return raw[:limit]

        response = Response()
        payload = probe.fetch_payload(
            5,
            "2026-12-26",
            "2026-12-26",
            opener=lambda request, timeout: response,
        )
        value = payload["data"][0]
        self.assertIsInstance(value, int)
        self.assertGreater(value.bit_length(), 14_000)
        self.assertEqual(response.limit, 1_000_001)



    def test_fetch_payload_accepts_exact_json_integer_digit_limit_when_negative_and_nested(self):
        # The inclusive limit counts decimal digits, not a leading minus sign,
        # and applies identically to nested JSON integer values.
        maximum = b"9" * 4_300
        cases = (
            (b'{"code":"0","data":[' + b"-" + maximum + b"]}", False),
            (b'{"code":"0","data":[{"nested":{"value":' + maximum + b"}}]}", True),
        )

        class Response:
            def __init__(self, raw):
                self.raw = raw
                self.limit = None
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                self.limit = limit
                return self.raw[:limit]

        for raw, nested in cases:
            with self.subTest(nested=nested):
                response = Response(raw)
                payload = probe.fetch_payload(
                    5,
                    "2026-12-26",
                    "2026-12-26",
                    opener=lambda request, timeout: response,
                )
                value = payload["data"][0]
                if nested:
                    value = value["nested"]["value"]
                self.assertIsInstance(value, int)
                self.assertGreater(value.bit_length(), 14_000)
                if nested:
                    self.assertGreater(value, 0)
                else:
                    self.assertLess(value, 0)
                self.assertEqual(response.limit, 1_000_001)


    def test_file_date_rejects_negative_integer_timestamp_aliases(self):
        # Negative epoch values can be converted to a plausible 1969 date;
        # archive metadata timestamps must be non-negative milliseconds.
        for module in (1, 5):
            for key in ("dateTs", "dataTs"):
                with self.subTest(module=module, key=key):
                    self.assertIsNone(probe._file_date({key: -1}, module))

    def test_file_date_rejects_boolean_timestamp_values(self):
        # bool is a subclass of int in Python, but JSON true/false are not
        # valid millisecond timestamps and must never create coverage.
        for timestamp in (False, True):
            with self.subTest(timestamp=timestamp):
                payload = {
                    "code": "0",
                    "data": [{
                        "details": [{
                            "instType": "SWAP",
                            "instFamily": "BTC-USDT",
                            "groupDetails": [{"dateTs": timestamp}],
                        }],
                    }],
                }
                result = probe.collect_listing(
                    5, payload, "2026-12-26", "2026-12-26"
                )
                self.assertEqual(len(result["unparsed_date_records"]), 1)
                self.assertEqual(
                    result["unparsed_date_records"][0]["date"], None
                )
                self.assertIn(
                    {"family": "BTC-USDT", "date": "2026-12-26"},
                    result["missing_cells"],
                )
                self.assertFalse(result["coverage_complete"])

    def test_file_date_rejects_oversized_numeric_string_timestamps(self):
        # JSON string timestamps bypass parse_int, so apply the same explicit
        # digit ceiling and normalize non-convertible digit-like strings.
        oversized = "9" * (probe._MAX_JSON_INTEGER_DIGITS + 1)
        for timestamp in (oversized, "²", "١٢٣", "１２３"):
            with self.subTest(timestamp_length=len(timestamp)):
                payload = {
                    "code": "0",
                    "data": [{
                        "details": [{
                            "instType": "SWAP",
                            "instFamily": "BTC-USDT",
                            "groupDetails": [{"dateTs": timestamp}],
                        }],
                    }],
                }
                result = probe.collect_listing(
                    5, payload, "2026-12-26", "2026-12-26"
                )
                self.assertEqual(len(result["unparsed_date_records"]), 1)
                self.assertIsNone(result["unparsed_date_records"][0]["date"])
                self.assertIn(
                    {"family": "BTC-USDT", "date": "2026-12-26"},
                    result["missing_cells"],
                )
                self.assertFalse(result["coverage_complete"])

if __name__ == "__main__":
    unittest.main()
