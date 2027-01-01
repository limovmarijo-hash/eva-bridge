"""Cycle 236: symbol-bound Bybit Linear SOLUSDT archive audit plumbing."""

import csv
import gzip
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import bybit_btc_daily_archive_audit as audit


class SolusdtArchiveParameterizationTests(unittest.TestCase):
    def test_archive_urls_are_bound_to_the_requested_supported_symbol(self):
        trade, book = audit.archive_urls("2026-12-26", "SOLUSDT")
        self.assertEqual(
            trade,
            "https://public.bybit.com/trading/SOLUSDT/SOLUSDT2026-12-26.csv.gz",
        )
        self.assertEqual(
            book,
            "https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/2026-12-26_SOLUSDT_ob200.data.zip",
        )
        with self.assertRaisesRegex(ValueError, "unsupported_bybit_linear_symbol"):
            audit.archive_urls("2026-12-26", "BTCUSDT/../SOLUSDT")

    def test_sol_book_replay_excludes_other_symbol_and_binds_topic(self):
        snapshot = {
            "topic": "orderbook.200.SOLUSDT", "type": "snapshot",
            "ts": 1000, "cts": 999,
            "data": {"s": "SOLUSDT", "u": 100, "seq": 500,
                     "b": [["100", "1"]], "a": [["101", "1"]]},
        }
        other = {
            "topic": "orderbook.200.BTCUSDT", "type": "snapshot",
            "ts": 1001, "cts": 1000,
            "data": {"s": "BTCUSDT", "u": 100, "seq": 501,
                     "b": [["200", "1"]], "a": [["201", "1"]]},
        }
        report = audit.audit_orderbook_lines(
            [json.dumps(snapshot), json.dumps(other)], symbol="SOLUSDT"
        )
        self.assertEqual(report["message_count"], 2)
        self.assertEqual(report["symbol_mismatches"], 1)
        self.assertEqual(report["book_replay_applied"], 1)
        self.assertEqual(report["book_replay_errors"], 0)
        self.assertTrue(report["book_replay_synced"])
        self.assertEqual(report["book_replay_final"]["best_bid"], ["100.0", "1.0"])

    def test_sol_trade_stream_counts_only_sol_rows(self):
        rows = [
            ["timestamp", "symbol", "side", "size", "price", "trdMatchID"],
            ["1798243200.100001", "SOLUSDT", "Buy", "2", "100", "sol-1"],
            ["1798243200.200002", "BTCUSDT", "Sell", "1", "50000", "btc-1"],
        ]
        stream = io.StringIO("\n".join(",".join(row) for row in rows) + "\n")
        report = audit.audit_trade_stream(stream, symbol="SOLUSDT")
        self.assertEqual(report["row_count"], 2)
        self.assertEqual(report["invalid_rows"], 0)
        self.assertEqual(report["symbol_mismatches"], 1)
        self.assertEqual(report["taker_side_counts"], {"Buy": 1})
        self.assertEqual(report["first_timestamp"], "1798243200.100001")
        self.assertEqual(report["last_timestamp"], "1798243200.100001")

    def test_bounded_trade_context_uses_requested_symbol(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trades.csv.gz"
            with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(
                    stream,
                    fieldnames=["timestamp", "symbol", "side", "size", "price", "trdMatchID"],
                )
                writer.writeheader()
                writer.writerow({"timestamp": "1.0", "symbol": "BTCUSDT", "side": "Buy",
                                 "size": "1", "price": "50000", "trdMatchID": "btc"})
                writer.writerow({"timestamp": "2.0", "symbol": "SOLUSDT", "side": "Sell",
                                 "size": "2", "price": "100", "trdMatchID": "sol"})
                writer.writerow({"timestamp": "3.0", "symbol": "SOLUSDT", "side": "Buy",
                                 "size": "1", "price": "101", "trdMatchID": "sol-next"})
            context = audit.audit_trade_event_context(path, "sol", symbol="SOLUSDT")
            self.assertEqual(context["target_trade"]["trdMatchID"], "sol")
            self.assertEqual(
                [item["trdMatchID"] for item in context["following_trades"]],
                ["sol-next"],
            )
            self.assertEqual(context["preceding_trades"], [])


if __name__ == "__main__":
    unittest.main()
