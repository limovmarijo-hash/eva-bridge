import unittest
from decimal import Decimal

from eva_tick_causal_flow_v4 import (
    CausalTradeTape,
    Trade,
    parse_aggtrade_row,
    timestamp_to_us,
)


class CausalV4Tests(unittest.TestCase):
    def tape(self):
        return CausalTradeTape([
            Trade(1, 100, Decimal("100"), Decimal("1"), False),
            Trade(2, 200, Decimal("101"), Decimal("1"), True),
            Trade(3, 200, Decimal("102"), Decimal("2"), False),
            Trade(4, 300, Decimal("103"), Decimal("1"), False),
        ], symbol="BTCUSDT", venue="BINANCE_SPOT", timestamp_unit="us")

    def valid_row(self):
        # Binance Spot aggTrades: agg ID, price, qty, first ID, last ID,
        # timestamp, buyer-maker, best-match.
        return ["10", "100.25", "0.5", "20", "22", "1760000000000", "false", "true"]

    def test_equal_cutoff_bucket_excluded(self):
        result = self.tape().signed_quote_flow_before(300, 250, latency_us=100)
        self.assertEqual(result["trade_count"], 1)
        self.assertEqual(result["last_included_ts_us"], 100)
        self.assertEqual(result["exclusive_cutoff_ts_us"], 200)

    def test_latency_moves_cutoff_back(self):
        result = self.tape().signed_quote_flow_before(400, 500, latency_us=100)
        self.assertEqual(result["trade_count"], 3)
        self.assertEqual(result["last_included_ts_us"], 200)

    def test_explicit_ms_unit(self):
        self.assertEqual(timestamp_to_us("1760000000000", "ms"), 1760000000000000)

    def test_explicit_us_unit(self):
        self.assertEqual(timestamp_to_us("1760000000000000", "us"), 1760000000000000)

    def test_missing_unit_rejected(self):
        with self.assertRaises(ValueError):
            timestamp_to_us("1760000000000", "")

    def test_complete_eight_field_row_preserves_all_schema_fields(self):
        trade = parse_aggtrade_row(self.valid_row(), timestamp_unit="ms")
        self.assertEqual(trade.agg_id, 10)
        self.assertEqual(trade.ts_us, 1760000000000000)
        self.assertEqual(trade.price, Decimal("100.25"))
        self.assertEqual(trade.qty, Decimal("0.5"))
        self.assertIs(trade.buyer_maker, False)
        self.assertEqual(trade.first_trade_id, 20)
        self.assertEqual(trade.last_trade_id, 22)
        self.assertIs(trade.best_match, True)

    def test_short_and_extra_columns_rejected(self):
        row = self.valid_row()
        for candidate in (row[:7], row + ["unexpected"]):
            with self.subTest(length=len(candidate)):
                with self.assertRaisesRegex(ValueError, "exactly eight"):
                    parse_aggtrade_row(candidate, timestamp_unit="ms")

    def test_non_integer_identifiers_rejected(self):
        for index, value in ((0, "1.0"), (3, "-1"), (4, "+2"), (0, "1e2")):
            row = self.valid_row()
            row[index] = value
            with self.subTest(index=index, value=value):
                with self.assertRaises(ValueError):
                    parse_aggtrade_row(row, timestamp_unit="ms")

    def test_non_ascii_identifier_digits_rejected(self):
        # CSV identifiers must use ASCII decimal digits, not Unicode lookalikes.
        for index in (0, 3, 4):
            row = self.valid_row()
            row[index] = "\u0661"
            with self.subTest(index=index):
                with self.assertRaisesRegex(ValueError, "nonnegative integer"):
                    parse_aggtrade_row(row, timestamp_unit="ms")

    def test_reversed_underlying_trade_id_range_rejected(self):
        row = self.valid_row()
        row[3], row[4] = "23", "22"
        with self.assertRaisesRegex(ValueError, "must not precede"):
            parse_aggtrade_row(row, timestamp_unit="ms")

    def test_both_boolean_columns_require_literal_tokens(self):
        for index in (6, 7):
            for value in ("yes", "TRUE", " false "):
                row = self.valid_row()
                row[index] = value
                with self.subTest(index=index, value=value):
                    with self.assertRaisesRegex(ValueError, "literal true or false"):
                        parse_aggtrade_row(row, timestamp_unit="ms")

    def test_invalid_decimal_rejected(self):
        row = self.valid_row()
        row[1] = "NaN"
        with self.assertRaises(ValueError):
            parse_aggtrade_row(row, timestamp_unit="ms")

    def test_trade_metadata_must_be_complete(self):
        with self.assertRaisesRegex(ValueError, "must be complete"):
            Trade(1, 100, Decimal("1"), Decimal("1"), False, first_trade_id=10)

    def test_nonchronological_rejected(self):
        with self.assertRaises(ValueError):
            CausalTradeTape([
                Trade(2, 200, Decimal(1), Decimal(1), False),
                Trade(3, 100, Decimal(1), Decimal(1), False),
            ], symbol="BTCUSDT", venue="BINANCE_SPOT", timestamp_unit="us")

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            CausalTradeTape([
                Trade(2, 100, Decimal(1), Decimal(1), False),
                Trade(2, 200, Decimal(1), Decimal(1), False),
            ], symbol="BTCUSDT", venue="BINANCE_SPOT", timestamp_unit="us")

    def test_overlapping_underlying_trade_id_ranges_rejected(self):
        with self.assertRaisesRegex(ValueError, "strictly increasing and non-overlapping"):
            CausalTradeTape([
                Trade(1, 100, Decimal("100"), Decimal("1"), False, 10, 12, True),
                Trade(2, 200, Decimal("101"), Decimal("1"), True, 12, 14, False),
            ], symbol="BTCUSDT", venue="BINANCE_SPOT", timestamp_unit="us")

    def test_gapped_underlying_trade_id_ranges_are_allowed(self):
        tape = CausalTradeTape([
            Trade(1, 100, Decimal("100"), Decimal("1"), False, 10, 12, True),
            Trade(2, 200, Decimal("101"), Decimal("1"), True, 15, 17, False),
        ], symbol="BTCUSDT", venue="BINANCE_SPOT", timestamp_unit="us")
        self.assertEqual(len(tape.trades), 2)

    def test_invalid_latency_rejected(self):
        with self.assertRaises(ValueError):
            self.tape().signed_quote_flow_before(300, 100, latency_us=-1)


if __name__ == "__main__":
    unittest.main()
