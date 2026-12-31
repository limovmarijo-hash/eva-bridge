import unittest
from decimal import Decimal

from eva_tick_causal_flow_v5 import (
    BinanceAggTrade,
    parse_aggtrade_row,
    parse_aggtrade_rows,
)


VALID = ["42", "100.25", "0.5", "900", "901", "1760000000000", "false", "true"]


class StrictAggTradeSchemaV5Tests(unittest.TestCase):
    def test_parses_all_eight_columns_and_explicit_milliseconds(self):
        record = parse_aggtrade_row(VALID, timestamp_unit="ms")
        self.assertIsInstance(record, BinanceAggTrade)
        self.assertEqual(record.agg_id, 42)
        self.assertEqual(record.price, Decimal("100.25"))
        self.assertEqual(record.quantity, Decimal("0.5"))
        self.assertEqual(record.first_trade_id, 900)
        self.assertEqual(record.last_trade_id, 901)
        self.assertEqual(record.timestamp_us, 1760000000000000)
        self.assertFalse(record.buyer_maker)
        self.assertTrue(record.best_match)

    def test_rejects_missing_column(self):
        with self.assertRaisesRegex(ValueError, "exactly eight"):
            parse_aggtrade_row(VALID[:-1], timestamp_unit="ms")

    def test_rejects_extra_column(self):
        with self.assertRaisesRegex(ValueError, "exactly eight"):
            parse_aggtrade_row(VALID + ["unexpected"], timestamp_unit="ms")

    def test_rejects_invalid_aggregate_id(self):
        row = VALID.copy()
        row[0] = "42.0"
        with self.assertRaisesRegex(ValueError, "aggregate ID"):
            parse_aggtrade_row(row, timestamp_unit="ms")

    def test_rejects_negative_underlying_trade_id(self):
        row = VALID.copy()
        row[3] = "-1"
        with self.assertRaisesRegex(ValueError, "first trade ID"):
            parse_aggtrade_row(row, timestamp_unit="ms")

    def test_rejects_reversed_underlying_trade_id_range(self):
        row = VALID.copy()
        row[3], row[4] = "902", "901"
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            parse_aggtrade_row(row, timestamp_unit="ms")

    def test_rejects_noncanonical_price_and_quantity_values(self):
        for index, value in ((1, "NaN"), (1, "Infinity"), (2, "0"), (2, "-0.1")):
            row = VALID.copy()
            row[index] = value
            with self.subTest(index=index, value=value):
                with self.assertRaises(ValueError):
                    parse_aggtrade_row(row, timestamp_unit="ms")

    def test_rejects_malformed_buyer_maker_flag(self):
        row = VALID.copy()
        row[6] = "yes"
        with self.assertRaisesRegex(ValueError, "buyer-maker"):
            parse_aggtrade_row(row, timestamp_unit="ms")

    def test_rejects_malformed_best_match_flag(self):
        row = VALID.copy()
        row[7] = "1"
        with self.assertRaisesRegex(ValueError, "best-match"):
            parse_aggtrade_row(row, timestamp_unit="ms")

    def test_requires_explicit_timestamp_unit(self):
        with self.assertRaisesRegex(ValueError, "timestamp unit"):
            parse_aggtrade_row(VALID, timestamp_unit="")

    def test_preserves_buyer_maker_sign_in_causal_trade(self):
        record = parse_aggtrade_row(VALID, timestamp_unit="ms")
        trade = record.to_causal_trade()
        self.assertEqual(trade.signed_quote_notional, Decimal("50.125"))

        seller_initiated = VALID.copy()
        seller_initiated[6] = "true"
        trade = parse_aggtrade_row(seller_initiated, timestamp_unit="ms").to_causal_trade()
        self.assertEqual(trade.signed_quote_notional, Decimal("-50.125"))

    def test_full_tape_rejects_duplicate_aggregate_ids(self):
        duplicate = VALID.copy()
        duplicate[5] = "1760000000001"
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            parse_aggtrade_rows(
                [VALID, duplicate],
                symbol="BTCUSDT",
                venue="BINANCE_UM",
                timestamp_unit="ms",
            )

    def test_full_tape_binds_symbol_venue_and_timestamp_unit(self):
        records, tape = parse_aggtrade_rows(
            [VALID],
            symbol="btcusdt",
            venue="binance_um",
            timestamp_unit="ms",
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(tape.symbol, "BTCUSDT")
        self.assertEqual(tape.venue, "BINANCE_UM")
        self.assertEqual(tape.timestamp_unit, "ms")
        self.assertEqual(tape.trades[0].agg_id, 42)


if __name__ == "__main__":
    unittest.main()
