import io
import json
import unittest

from project2_linear_decimal_replay_audit import ReplayAuditError, replay_jsonl


def event(kind, update_id, sequence, ts, bids=None, asks=None):
    return {
        "topic": "orderbook.200.BTCUSDT",
        "type": kind,
        "ts": ts,
        "cts": ts,
        "data": {
            "s": "BTCUSDT",
            "u": update_id,
            "seq": sequence,
            "b": bids if bids is not None else [["100", "2"], ["99", "3"]],
            "a": asks if asks is not None else [["101", "4"], ["102", "5"]],
        },
    }


class DecimalReplayAuditTests(unittest.TestCase):
    def test_replays_snapshot_delta_and_terminal_snapshot(self):
        rows = [
            event("snapshot", 10, 100, 1000),
            event("delta", 14, 105, 1001, [["100", "1"], ["99", "0"]], []),
            event("snapshot", 14, 105, 1002, [["100", "1"]], [["101", "4"]]),
        ]
        report = replay_jsonl(
            io.StringIO("\n".join(json.dumps(row) for row in rows)),
            "BTCUSDT",
        )
        self.assertEqual(report["events"], 3)
        self.assertEqual(report["applied_events"], 3)
        self.assertEqual(report["snapshots"], 2)
        self.assertEqual(report["deltas"], 1)
        self.assertEqual(report["snapshots_after_first"], 1)
        self.assertEqual(report["snapshot_same_u_seq_as_previous"], 1)
        self.assertEqual(report["last_update_id"], 14)
        self.assertEqual(report["last_sequence"], 105)
        self.assertEqual(report["final_bid_levels"], 1)
        self.assertEqual(report["final_ask_levels"], 1)

    def test_rejects_invalid_utf8_on_exact_binary_stream_line(self):
        valid_snapshot = json.dumps(event("snapshot", 10, 100, 1000)).encode("utf-8")
        stream = io.BytesIO(valid_snapshot + b"\n" + b"\xff")
        with self.assertRaisesRegex(ReplayAuditError, "invalid_utf8_at_line:2"):
            replay_jsonl(stream, "BTCUSDT")

    def test_rejects_delta_before_initial_snapshot(self):
        row = event("delta", 11, 101, 1001, [], [])
        with self.assertRaisesRegex(ReplayAuditError, "book_replay_rejected"):
            replay_jsonl(io.StringIO(json.dumps(row)), "BTCUSDT")

    def test_rejects_malformed_json_fail_closed(self):
        with self.assertRaisesRegex(ReplayAuditError, "invalid_json_at_line:2"):
            replay_jsonl(
                io.StringIO(json.dumps(event("snapshot", 10, 100, 1000)) + "\nnot-json"),
                "BTCUSDT",
            )

    def test_rejects_non_object_event_fail_closed(self):
        with self.assertRaisesRegex(ReplayAuditError, "non_object_event_at_line:1"):
            replay_jsonl(io.StringIO("[]"), "BTCUSDT")

    def test_rejects_unknown_event_type_fail_closed(self):
        row = event("unknown", 10, 100, 1000)
        with self.assertRaisesRegex(ReplayAuditError, "book_replay_rejected"):
            replay_jsonl(io.StringIO(json.dumps(row)), "BTCUSDT")

    def test_rejects_duplicate_top_level_json_key(self):
        raw = (
            '{"topic":"orderbook.200.BTCUSDT","topic":"orderbook.200.SOLUSDT",'
            '"type":"snapshot","ts":1000,"cts":1000,'
            '"data":{"s":"BTCUSDT","u":10,"seq":100,'
            '"b":[["100","2"]],"a":[["101","3"]]}}'
        )
        with self.assertRaisesRegex(ReplayAuditError, "duplicate_json_key_at_line:1"):
            replay_jsonl(io.StringIO(raw), "BTCUSDT")

    def test_rejects_duplicate_nested_key(self):
        raw = (
            '{"topic":"orderbook.200.BTCUSDT","type":"snapshot",'
            '"ts":1000,"cts":1000,'
            '"data":{"s":"BTCUSDT","s":"SOLUSDT","u":10,"seq":100,'
            '"b":[["100","2"]],"a":[["101","3"]]}}'
        )
        with self.assertRaisesRegex(ReplayAuditError, "duplicate_json_key_at_line:1"):
            replay_jsonl(io.StringIO(raw), "BTCUSDT")

    def test_rejects_escaped_duplicate_key_alias(self):
        raw = (
            '{"topic":"orderbook.200.BTCUSDT","type":"snapshot",'
            '"ts":1000,"cts":1000,'
            '"data":{"s":"BTCUSDT","\\u0073":"SOLUSDT","u":10,"seq":100,'
            '"b":[["100","2"]],"a":[["101","3"]]}}'
        )
        with self.assertRaisesRegex(ReplayAuditError, "duplicate_json_key_at_line:1"):
            replay_jsonl(io.StringIO(raw), "BTCUSDT")


    def test_rejects_truncated_utf8_after_blank_crlf_line_with_exact_line_number(self):
        valid_snapshot = json.dumps(event("snapshot", 10, 100, 1000)).encode("utf-8")
        stream = io.BytesIO(valid_snapshot + b"\r\n" + b"\r\n" + b"\xf0\x9f\n")
        with self.assertRaisesRegex(ReplayAuditError, "invalid_utf8_at_line:3"):
            replay_jsonl(stream, "BTCUSDT")


    def test_rejects_utf8_decode_error_raised_by_text_iterator_at_exact_line(self):
        class FailingTextIterator:
            def __init__(self):
                self.rows = iter([json.dumps(event("snapshot", 10, 100, 1000)) + "\n"])

            def __iter__(self):
                return self

            def __next__(self):
                try:
                    return next(self.rows)
                except StopIteration:
                    raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")

        with self.assertRaisesRegex(ReplayAuditError, "invalid_utf8_at_line:2"):
            replay_jsonl(FailingTextIterator(), "BTCUSDT")




    def test_iterator_utf8_error_after_blank_text_lines_reports_physical_line(self):
        class FailingTextIterator:
            def __init__(self):
                self.rows = iter([
                    json.dumps(event("snapshot", 10, 100, 1000)) + "\n",
                    "\r\n",
                    "\n",
                ])

            def __iter__(self):
                return self

            def __next__(self):
                try:
                    return next(self.rows)
                except StopIteration:
                    raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")

        with self.assertRaisesRegex(ReplayAuditError, "invalid_utf8_at_line:4"):
            replay_jsonl(FailingTextIterator(), "BTCUSDT")


    def test_iterator_utf8_error_before_first_record_reports_line_one(self):
        class FailingTextIterator:
            def __iter__(self):
                return self

            def __next__(self):
                raise UnicodeDecodeError("utf-8", b"\\xff", 0, 1, "invalid start byte")

        with self.assertRaisesRegex(ReplayAuditError, "invalid_utf8_at_line:1"):
            replay_jsonl(FailingTextIterator(), "BTCUSDT")


    def test_iterator_construction_utf8_error_reports_line_one(self):
        class FailingIteratorConstruction:
            def __iter__(self):
                raise UnicodeDecodeError("utf-8", b"\\xff", 0, 1, "invalid start byte")

        with self.assertRaisesRegex(ReplayAuditError, "invalid_utf8_at_line:1"):
            replay_jsonl(FailingIteratorConstruction(), "BTCUSDT")


if __name__ == "__main__":
    unittest.main()
