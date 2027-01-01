"""Project 2 cycle 229: strict Binance USD-M Futures aggTrades parsing."""

import unittest
from decimal import Decimal

from eva_tick_causal_flow_v4 import (
    CausalTradeTape,
    Trade,
    parse_aggtrade_row,
    parse_um_aggtrade_row,
)


class UsdmAggTradeSchemaTests(unittest.TestCase):
    def valid_row(self):
        # Binance USD-M Futures aggTrades: a, p, q, f, l, T, m.
        return ["26129", "0.01633102", "4.70443515", "27781", "27781", "1498793709153", "true"]

    def test_seven_field_futures_row_preserves_fields_and_ms_timestamp(self):
        trade = parse_um_aggtrade_row(self.valid_row())
        self.assertEqual(trade.agg_id, 26129)
        self.assertEqual(trade.ts_us, 1498793709153000)
        self.assertEqual(trade.price, Decimal("0.01633102"))
        self.assertEqual(trade.qty, Decimal("4.70443515"))
        self.assertIs(trade.buyer_maker, True)
        self.assertEqual(trade.first_trade_id, 27781)
        self.assertEqual(trade.last_trade_id, 27781)
        self.assertIsNone(trade.best_match)

    def test_futures_parser_rejects_spot_eight_field_schema(self):
        with self.assertRaisesRegex(ValueError, "exactly seven"):
            parse_um_aggtrade_row(self.valid_row() + ["true"])

    def test_spot_parser_remains_strictly_eight_fields(self):
        with self.assertRaisesRegex(ValueError, "exactly eight"):
            parse_aggtrade_row(self.valid_row(), timestamp_unit="ms")

    def test_non_ascii_or_malformed_identifiers_rejected(self):
        for index, value in ((0, "1.0"), (3, "-1"), (4, "+2"), (0, "\\u0661")):
            row = self.valid_row()
            row[index] = value
            with self.subTest(index=index, value=value):
                with self.assertRaisesRegex(ValueError, "nonnegative integer"):
                    parse_um_aggtrade_row(row)

    def test_reversed_underlying_trade_range_rejected(self):
        row = self.valid_row()
        row[3], row[4] = "27782", "27781"
        with self.assertRaisesRegex(ValueError, "must not precede"):
            parse_um_aggtrade_row(row)

    def test_buyer_maker_requires_literal_lowercase_boolean(self):
        for value in ("TRUE", "False", "yes", " false "):
            row = self.valid_row()
            row[6] = value
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "literal true or false"):
                    parse_um_aggtrade_row(row)

    def test_nonpositive_price_and_quantity_rejected(self):
        for index, value in ((1, "0"), (1, "-1"), (2, "0"), (2, "NaN")):
            row = self.valid_row()
            row[index] = value
            with self.subTest(index=index, value=value):
                with self.assertRaises(ValueError):
                    parse_um_aggtrade_row(row)

    def test_future_trade_metadata_allows_absent_best_match_flag(self):
        trade = Trade(
            1, 1000, Decimal("1"), Decimal("1"), False,
            first_trade_id=10, last_trade_id=12, best_match=None,
        )
        self.assertEqual((trade.first_trade_id, trade.last_trade_id), (10, 12))
        self.assertIsNone(trade.best_match)

    def test_partial_underlying_metadata_still_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be complete"):
            Trade(
                1, 1000, Decimal("1"), Decimal("1"), False,
                first_trade_id=10,
            )

    def test_futures_tape_rejects_overlapping_underlying_ranges(self):
        first = parse_um_aggtrade_row(self.valid_row())
        second_row = ["26130", "0.01633103", "1", "27781", "27782", "1498793709154", "false"]
        second = parse_um_aggtrade_row(second_row)
        with self.assertRaisesRegex(ValueError, "strictly increasing and non-overlapping"):
            CausalTradeTape(
                [first, second],
                symbol="BTCUSDT",
                venue="BINANCE_USDM",
                timestamp_unit="ms",
            )

    def test_futures_tape_allows_gaps_between_underlying_ranges(self):
        first = parse_um_aggtrade_row(self.valid_row())
        second_row = ["26130", "0.01633103", "1", "27783", "27784", "1498793709154", "false"]
        second = parse_um_aggtrade_row(second_row)
        tape = CausalTradeTape(
            [first, second],
            symbol="BTCUSDT",
            venue="BINANCE_USDM",
            timestamp_unit="ms",
        )
        self.assertEqual(len(tape.trades), 2)
        self.assertEqual(tape.trades[1].ts_us - tape.trades[0].ts_us, 1000)


if __name__ == "__main__":
    unittest.main()
