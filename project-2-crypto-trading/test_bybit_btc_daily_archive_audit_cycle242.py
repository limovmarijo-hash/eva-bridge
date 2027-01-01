"""Cycle 242: require a non-empty trade match identifier per symbol row."""

import io
import unittest

import bybit_btc_daily_archive_audit as audit


class TradeMatchIdentifierValidationTests(unittest.TestCase):
    def test_missing_and_blank_match_ids_are_invalid_and_reported(self):
        rows = [
            ["timestamp", "symbol", "side", "size", "price", "trdMatchID"],
            ["1798243200.100001", "SOLUSDT", "Buy", "2", "100", ""],
            ["1798243200.200002", "SOLUSDT", "Sell", "1", "101", "   "],
            ["1798243200.300003", "SOLUSDT", "Buy", "3", "102", "sol-valid-1"],
            ["1798243200.400004", "BTCUSDT", "Sell", "1", "50000", ""],
        ]
        stream = io.StringIO(
            "\n".join(",".join(row) for row in rows) + "\n"
        )

        report = audit.audit_trade_stream(stream, symbol="SOLUSDT")

        self.assertEqual(report["row_count"], 4)
        self.assertEqual(report["invalid_rows"], 2)
        self.assertEqual(report["missing_trade_match_ids"], 2)
        self.assertEqual(report["symbol_mismatches"], 1)
        self.assertEqual(report["taker_side_counts"], {"Buy": 1})
        self.assertEqual(report["first_timestamp"], "1798243200.300003")
        self.assertEqual(report["last_timestamp"], "1798243200.300003")

    def test_valid_match_id_is_preserved_as_clock_alignment_provenance(self):
        rows = [
            ["timestamp", "symbol", "side", "size", "price", "trdMatchID"],
            ["1798243200.100001", "SOLUSDT", "Buy", "2", "100", "sol-match-123"],
        ]
        stream = io.StringIO(
            "\n".join(",".join(row) for row in rows) + "\n"
        )

        report = audit.audit_trade_stream(stream, symbol="SOLUSDT")

        self.assertEqual(report["invalid_rows"], 0)
        self.assertEqual(report["missing_trade_match_ids"], 0)
        self.assertEqual(report["taker_side_counts"], {"Buy": 1})


if __name__ == "__main__":
    unittest.main()
