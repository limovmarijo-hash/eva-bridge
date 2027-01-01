import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from bybit_btc_orderbook_snapshot_delta_replay import (
    replay_orderbook_archive,
    replay_orderbook_lines,
)


def message(kind, ts, cts, update_id, sequence, bids, asks):
    return {
        "topic": "orderbook.200.BTCUSDT",
        "type": kind,
        "ts": ts,
        "cts": cts,
        "data": {
            "s": "BTCUSDT",
            "b": bids,
            "a": asks,
            "u": update_id,
            "seq": sequence,
        },
    }


class BybitBtcSnapshotDeltaReplayTests(unittest.TestCase):
    def _valid_messages(self):
        return [
            message("snapshot", 1000, 998, 1, 10,
                    [["100", "1"], ["99", "2"]],
                    [["101", "1"], ["102", "2"]]),
            message("delta", 1100, 1098, 2, 11,
                    [["100", "1.5"], ["99", "0"], ["98", "0.5"]],
                    [["102", "2.5"]]),
            message("snapshot", 1200, 1198, 3, 12,
                    [["100", "1.5"], ["98", "0.5"]],
                    [["101", "1"], ["102", "2.5"]]),
        ]

    def test_duplicate_price_levels_are_rejected_before_replay_state_mutation(self):
        duplicate_sides = (
            ("bids", [["97", "50"], ["97", "0"]], []),
            ("asks", [], [["103", "50"], ["103", "0"]]),
        )
        for side, duplicate_bids, duplicate_asks in duplicate_sides:
            with self.subTest(side=side):
                valid = self._valid_messages()
                invalid = message(
                    "delta", 9000, 8998, 90, 900,
                    duplicate_bids, duplicate_asks,
                )
                lines = [json.dumps(valid[0]), json.dumps(invalid)]
                lines.extend(json.dumps(item) for item in valid[1:])
                report = replay_orderbook_lines(lines, depth=2)

                self.assertEqual(report["missing_fields"], 1)
                self.assertEqual(report["parse_errors"], 0)
                self.assertEqual(report["timestamp_regressions"], 0)
                self.assertEqual(report["cts_regressions"], 0)
                self.assertEqual(report["update_id_regressions"], 0)
                self.assertEqual(report["sequence_regressions"], 0)
                self.assertEqual(report["first_ts"], 1000)
                self.assertEqual(report["last_ts"], 1200)
                self.assertEqual(report["first_cts"], 998)
                self.assertEqual(report["last_cts"], 1198)
                self.assertEqual(report["snapshot_count"], 2)
                self.assertEqual(report["delta_count"], 1)
                self.assertEqual(report["delta_price_updates"], 4)
                self.assertTrue(report["final_snapshot_matches"])
                self.assertTrue(report["all_snapshot_comparisons_match"])

    def test_replays_deltas_and_matches_next_snapshot_exactly(self):
        lines = [json.dumps(item) for item in self._valid_messages()]
        report = replay_orderbook_lines(lines, depth=2)
        self.assertEqual(report["snapshot_count"], 2)
        self.assertEqual(report["delta_count"], 1)
        self.assertEqual(report["snapshot_comparisons"][0]["matches"], True)
        self.assertTrue(report["final_snapshot_matches"])
        self.assertTrue(report["all_snapshot_comparisons_match"])
        self.assertEqual(report["zero_size_deletions"], 1)
        self.assertEqual(report["deletion_misses"], 0)

    def test_detects_size_mismatch_at_final_snapshot(self):
        messages = self._valid_messages()
        messages[-1]["data"]["a"][1][1] = "2.6"
        report = replay_orderbook_lines([json.dumps(item) for item in messages], depth=2)
        self.assertFalse(report["final_snapshot_matches"])
        self.assertFalse(report["all_snapshot_comparisons_match"])
        self.assertEqual(
            report["snapshot_comparisons"][-1]["ask"]["size_mismatch_count"], 1
        )

    def test_records_update_id_gaps_without_silently_repairing(self):
        messages = self._valid_messages()
        messages[1]["data"]["u"] = 4
        messages[-1]["data"]["u"] = 5
        report = replay_orderbook_lines([json.dumps(item) for item in messages], depth=2)
        self.assertEqual(report["update_id_gap_events"], 1)
        self.assertEqual(report["update_ids_skipped"], 2)

    def test_delta_before_initial_snapshot_is_not_accepted(self):
        delta = message("delta", 1100, 1098, 2, 11, [["100", "1"]], [])
        report = replay_orderbook_lines([json.dumps(delta)], depth=2)
        self.assertEqual(report["parse_errors"], 1)
        self.assertEqual(report["snapshot_count"], 0)

    def test_foreign_or_missing_symbol_events_do_not_mutate_btc_replay(self):
        for symbol_state in ("foreign", "missing"):
            with self.subTest(symbol_state=symbol_state):
                foreign = message(
                    "delta", 9000, 8998, 90, 900,
                    [["97", "50"]], [["103", "50"]],
                )
                if symbol_state == "missing":
                    del foreign["data"]["s"]
                else:
                    foreign["data"]["s"] = "ETHUSDT"

                valid = self._valid_messages()
                lines = [json.dumps(item) for item in [valid[0], foreign, valid[1], valid[2]]]
                report = replay_orderbook_lines(lines, depth=2)

                self.assertEqual(report["message_count"], 4)
                self.assertEqual(report["missing_fields"], int(symbol_state == "missing"))
                self.assertEqual(report["symbol_mismatches"], int(symbol_state == "foreign"))
                self.assertEqual(report["parse_errors"], 0)
                self.assertEqual(report["timestamp_regressions"], 0)
                self.assertEqual(report["cts_regressions"], 0)
                self.assertEqual(report["update_id_regressions"], 0)
                self.assertEqual(report["sequence_regressions"], 0)
                self.assertEqual(report["first_ts"], 1000)
                self.assertEqual(report["last_ts"], 1200)
                self.assertEqual(report["first_cts"], 998)
                self.assertEqual(report["last_cts"], 1198)
                self.assertEqual(report["snapshot_count"], 2)
                self.assertEqual(report["delta_count"], 1)
                self.assertTrue(report["final_snapshot_matches"])
                self.assertTrue(report["all_snapshot_comparisons_match"])

    def test_delta_before_initial_snapshot_does_not_mutate_replay_state(self):
        premature = message(
            "delta", 1100, 1098, 2, 11,
            [["100", "9"]], [["101", "9"]],
        )
        lines = [json.dumps(premature)] + [
            json.dumps(item) for item in self._valid_messages()
        ]
        report = replay_orderbook_lines(lines, depth=2)

        self.assertEqual(report["parse_errors"], 1)
        self.assertEqual(report["snapshot_count"], 2)
        self.assertEqual(report["delta_count"], 1)
        self.assertEqual(report["timestamp_regressions"], 0)
        self.assertEqual(report["cts_regressions"], 0)
        self.assertEqual(report["update_id_regressions"], 0)
        self.assertEqual(report["sequence_regressions"], 0)
        self.assertEqual(report["first_ts"], 1000)
        self.assertEqual(report["last_ts"], 1200)
        self.assertEqual(report["first_cts"], 998)
        self.assertEqual(report["last_cts"], 1198)
        self.assertTrue(report["final_snapshot_matches"])
        self.assertTrue(report["all_snapshot_comparisons_match"])

    def test_replay_requires_actual_json_integers_before_state_mutation(self):
        invalid_fields = (
            ("ts", True, "message"),
            ("cts", 1100.5, "message"),
            ("u", "4", "data"),
            ("seq", False, "data"),
        )
        for field, invalid_value, section in invalid_fields:
            with self.subTest(field=field, value=invalid_value):
                valid = self._valid_messages()
                invalid = message(
                    "delta", 9000, 8998, 90, 900,
                    [["97", "50"]], [["103", "50"]],
                )
                target = invalid if section == "message" else invalid["data"]
                target[field] = invalid_value
                lines = [json.dumps(valid[0]), json.dumps(invalid)]
                lines.extend(json.dumps(item) for item in valid[1:])
                report = replay_orderbook_lines(lines, depth=2)

                self.assertEqual(report["missing_fields"], 1)
                self.assertEqual(report["timestamp_regressions"], 0)
                self.assertEqual(report["cts_regressions"], 0)
                self.assertEqual(report["update_id_regressions"], 0)
                self.assertEqual(report["sequence_regressions"], 0)
                self.assertEqual(report["first_ts"], 1000)
                self.assertEqual(report["last_ts"], 1200)
                self.assertEqual(report["first_cts"], 998)
                self.assertEqual(report["last_cts"], 1198)
                self.assertEqual(report["snapshot_count"], 2)
                self.assertEqual(report["delta_count"], 1)
                self.assertTrue(report["final_snapshot_matches"])
                self.assertTrue(report["all_snapshot_comparisons_match"])

    def test_duplicate_json_keys_are_rejected_at_every_depth(self):
        escaped_equivalent = json.loads(r'{"s":"BTCUSDT","\u0073":"ETHUSDT"}')
        self.assertEqual(escaped_equivalent, {"s": "ETHUSDT"})

        duplicate_lines = [
            r'{"type":"snapshot","type":"delta","ts":9000,"cts":8998,"data":{"s":"BTCUSDT","b":[],"a":[],"u":90,"seq":900}}',
            r'{"type":"snapshot","ts":9000,"cts":8998,"data":{"s":"BTCUSDT","\u0073":"ETHUSDT","b":[],"a":[],"u":90,"seq":900}}',
        ]
        valid_lines = [json.dumps(item) for item in self._valid_messages()]
        report = replay_orderbook_lines(duplicate_lines + valid_lines, depth=2)

        self.assertEqual(report["parse_errors"], 2)
        self.assertEqual(report["message_count"], 3)
        self.assertEqual(report["snapshot_count"], 2)
        self.assertEqual(report["delta_count"], 1)
        self.assertEqual(report["timestamp_regressions"], 0)
        self.assertEqual(report["cts_regressions"], 0)
        self.assertTrue(report["final_snapshot_matches"])
        self.assertTrue(report["all_snapshot_comparisons_match"])

    def test_nonstandard_json_constants_are_rejected_without_state_mutation(self):
        valid = self._valid_messages()
        invalid_events = []
        for constant in (float("nan"), float("inf"), float("-inf")):
            invalid = message(
                "delta", 9000, 8998, 90, 900,
                [["97", "50"]], [["103", "50"]],
            )
            invalid["extension_metric"] = constant
            invalid_events.append(json.dumps(invalid))

        lines = [json.dumps(valid[0]), *invalid_events]
        lines.extend(json.dumps(item) for item in valid[1:])
        report = replay_orderbook_lines(lines, depth=2)

        self.assertEqual(report["parse_errors"], 3)
        self.assertEqual(report["message_count"], 3)
        self.assertEqual(report["snapshot_count"], 2)
        self.assertEqual(report["delta_count"], 1)
        self.assertEqual(report["timestamp_regressions"], 0)
        self.assertEqual(report["cts_regressions"], 0)
        self.assertEqual(report["update_id_regressions"], 0)
        self.assertEqual(report["sequence_regressions"], 0)
        self.assertEqual(report["first_ts"], 1000)
        self.assertEqual(report["last_ts"], 1200)
        self.assertTrue(report["final_snapshot_matches"])
        self.assertTrue(report["all_snapshot_comparisons_match"])

    def test_replay_archive_reads_zip_member_to_eof(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "book.data.zip"
            lines = "\n".join(json.dumps(item) for item in self._valid_messages()) + "\n"
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("book.data", lines)
            report = replay_orderbook_archive(path, depth=2)
            self.assertTrue(report["zip_crc_checked"])
            self.assertEqual(report["member_name"], "book.data")
            self.assertTrue(report["all_snapshot_comparisons_match"])


    def test_duplicate_snapshot_levels_are_rejected_without_state_mutation(self):
        duplicate_sides = (
            ("bids", [["97.0", "0"], ["97", "50"]], []),
            ("asks", [], [["103.0", "0"], ["103", "50"]]),
        )
        for position in ("before_initial", "between_valid"):
            for side, duplicate_bids, duplicate_asks in duplicate_sides:
                with self.subTest(position=position, side=side):
                    valid = self._valid_messages()
                    invalid = message(
                        "snapshot", 9000, 8998, 90, 900,
                        duplicate_bids, duplicate_asks,
                    )
                    if position == "before_initial":
                        sequence = [invalid, *valid]
                    else:
                        sequence = [valid[0], invalid, *valid[1:]]
                    report = replay_orderbook_lines(
                        [json.dumps(item) for item in sequence], depth=2
                    )

                    self.assertEqual(report["missing_fields"], 1)
                    self.assertEqual(report["parse_errors"], 0)
                    self.assertEqual(report["timestamp_regressions"], 0)
                    self.assertEqual(report["cts_regressions"], 0)
                    self.assertEqual(report["update_id_regressions"], 0)
                    self.assertEqual(report["sequence_regressions"], 0)
                    self.assertEqual(report["first_ts"], 1000)
                    self.assertEqual(report["last_ts"], 1200)
                    self.assertEqual(report["first_cts"], 998)
                    self.assertEqual(report["last_cts"], 1198)
                    self.assertEqual(report["snapshot_count"], 2)
                    self.assertEqual(report["delta_count"], 1)
                    self.assertTrue(report["final_snapshot_matches"])
                    self.assertTrue(report["all_snapshot_comparisons_match"])


    def test_numeric_json_price_or_size_values_are_rejected_before_state_mutation(self):
        invalid_rows = (
            ("numeric bid price", [[97, "1"]], []),
            ("numeric bid size", [["97", 1.5]], []),
            ("numeric ask price", [], [[103.0, "1"]]),
            ("numeric ask size", [], [["103", 2]]),
        )
        for label, bids, asks in invalid_rows:
            for position in ("before_initial", "between_valid"):
                with self.subTest(case=label, position=position):
                    valid = self._valid_messages()
                    invalid = message("snapshot", 9000, 8998, 90, 900, bids, asks)
                    sequence = (
                        [invalid, *valid]
                        if position == "before_initial"
                        else [valid[0], invalid, *valid[1:]]
                    )
                    report = replay_orderbook_lines(
                        [json.dumps(item) for item in sequence], depth=2
                    )
                    self.assertEqual(report["missing_fields"], 1)
                    self.assertEqual(report["parse_errors"], 0)
                    self.assertEqual(report["first_ts"], 1000)
                    self.assertEqual(report["last_ts"], 1200)
                    self.assertEqual(report["first_cts"], 998)
                    self.assertEqual(report["last_cts"], 1198)
                    self.assertEqual(report["snapshot_count"], 2)
                    self.assertEqual(report["delta_count"], 1)
                    self.assertEqual(report["timestamp_regressions"], 0)
                    self.assertEqual(report["cts_regressions"], 0)
                    self.assertEqual(report["update_id_regressions"], 0)
                    self.assertEqual(report["sequence_regressions"], 0)
                    self.assertTrue(report["final_snapshot_matches"])
                    self.assertTrue(report["all_snapshot_comparisons_match"])


    def test_numeric_json_delta_price_or_size_is_rejected_without_state_mutation(self):
        invalid_rows = (
            ("numeric bid price", [[97, "1"]], []),
            ("numeric bid size", [["97", 1.5]], []),
            ("numeric ask price", [], [[103.0, "1"]]),
            ("numeric ask size", [], [["103", 2]]),
        )
        for label, bids, asks in invalid_rows:
            with self.subTest(case=label):
                valid = self._valid_messages()
                invalid = message("delta", 9000, 8998, 90, 900, bids, asks)
                sequence = [valid[0], invalid, *valid[1:]]
                report = replay_orderbook_lines(
                    [json.dumps(item) for item in sequence], depth=2
                )

                self.assertEqual(report["missing_fields"], 1)
                self.assertEqual(report["parse_errors"], 0)
                self.assertEqual(report["first_ts"], 1000)
                self.assertEqual(report["last_ts"], 1200)
                self.assertEqual(report["first_cts"], 998)
                self.assertEqual(report["last_cts"], 1198)
                self.assertEqual(report["snapshot_count"], 2)
                self.assertEqual(report["delta_count"], 1)
                self.assertEqual(report["delta_price_updates"], 4)
                self.assertEqual(report["timestamp_regressions"], 0)
                self.assertEqual(report["cts_regressions"], 0)
                self.assertEqual(report["update_id_regressions"], 0)
                self.assertEqual(report["sequence_regressions"], 0)
                self.assertTrue(report["final_snapshot_matches"])
                self.assertTrue(report["all_snapshot_comparisons_match"])


    def test_snapshot_mismatch_retains_complete_bounded_price_level_evidence(self):
        messages = self._valid_messages()
        messages[-1]["data"]["b"] = [["100", "1.6"], ["97", "0.5"]]
        messages[-1]["data"]["a"] = [["101", "1"], ["103", "0.75"]]
        report = replay_orderbook_lines(
            [json.dumps(item) for item in messages], depth=2
        )
        comparison = report["snapshot_comparisons"][-1]
        self.assertFalse(comparison["matches"])
        self.assertEqual(comparison["bid"]["missing_from_replay"], ["97"])
        self.assertEqual(comparison["bid"]["extra_in_replay"], ["98"])
        self.assertEqual(comparison["bid"]["size_mismatches"], [
            {"price": "100", "replay_size": "1.5", "snapshot_size": "1.6"}
        ])
        self.assertEqual(comparison["ask"]["missing_from_replay"], ["103"])
        self.assertEqual(comparison["ask"]["extra_in_replay"], ["102"])
        self.assertEqual(comparison["ask"]["size_mismatches"], [])
        self.assertLessEqual(
            len(comparison["bid"]["missing_from_replay"]), 2
        )
        self.assertLessEqual(
            len(comparison["ask"]["size_mismatches"]), 2
        )

if __name__ == "__main__":
    unittest.main()
