import unittest
from decimal import Decimal

from eva_tick_causal_flow_v4 import CausalTradeTape
from eva_tick_causal_flow_v6 import (
    BinanceAggTradeV6, parse_aggtrade_row, parse_aggtrade_rows,
)

UM = ["42", "100.25", "0.5", "900", "901", "1760000000000", "false"]
SPOT = UM + ["true"]
UM_REST_WITH_NORMAL_QUANTITY = ["42", "100.25", "0.5", "0.49", "900", "901", "1760000000000", "false"]


class MarketSpecificAggTradeV6Tests(unittest.TestCase):
    def test_parses_exact_seven_column_usdm_row(self):
        record = parse_aggtrade_row(UM, market_type="um", timestamp_unit="ms")
        self.assertIsInstance(record, BinanceAggTradeV6)
        self.assertEqual(record.market_type, "um")
        self.assertEqual(record.timestamp_us, 1760000000000000)
        self.assertIsNone(record.best_match)
        self.assertEqual(record.to_causal_trade().signed_quote_notional, Decimal("50.125"))

    def test_rejects_eight_columns_for_usdm(self):
        with self.assertRaisesRegex(ValueError, "exactly 7"):
            parse_aggtrade_row(SPOT, market_type="um", timestamp_unit="ms")

    def test_rejects_distinct_eight_field_usdm_rest_payload(self):
        # REST includes nq (normal quantity); this archive CSV parser must not
        # silently reinterpret that field as a Spot best-match flag.
        with self.assertRaisesRegex(ValueError, "exactly 7"):
            parse_aggtrade_row(UM_REST_WITH_NORMAL_QUANTITY, market_type="um", timestamp_unit="ms")

    def test_parses_exact_eight_column_spot_row(self):
        record = parse_aggtrade_row(SPOT, market_type="spot", timestamp_unit="ms")
        self.assertTrue(record.best_match)

    def test_rejects_seven_columns_for_spot(self):
        with self.assertRaisesRegex(ValueError, "exactly 8"):
            parse_aggtrade_row(UM, market_type="spot", timestamp_unit="ms")

    def test_rejects_unknown_market_type(self):
        with self.assertRaisesRegex(ValueError, "market_type"):
            parse_aggtrade_row(UM, market_type="coinm", timestamp_unit="ms")

    def test_rejects_invalid_ids_and_reversed_underlying_range(self):
        for index, value in ((0, "1.0"), (3, "-1"), (4, "899")):
            row = UM.copy()
            row[index] = value
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                parse_aggtrade_row(row, market_type="um", timestamp_unit="ms")

    def test_rejects_nonfinite_or_nonpositive_values(self):
        for index, value in ((1, "NaN"), (1, "Infinity"), (2, "0"), (2, "-1")):
            row = UM.copy()
            row[index] = value
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                parse_aggtrade_row(row, market_type="um", timestamp_unit="ms")

    def test_rejects_nonliteral_boolean(self):
        row = UM.copy()
        row[6] = "1"
        with self.assertRaisesRegex(ValueError, "buyer-maker"):
            parse_aggtrade_row(row, market_type="um", timestamp_unit="ms")

    def test_requires_explicit_timestamp_unit(self):
        with self.assertRaisesRegex(ValueError, "timestamp unit"):
            parse_aggtrade_row(UM, market_type="um", timestamp_unit="")

    def test_full_tape_retains_market_identity_and_order_checks(self):
        records, tape = parse_aggtrade_rows(
            [UM], market_type="um", symbol="btcusdt",
            venue="binance_um", timestamp_unit="ms",
        )
        self.assertEqual(len(records), 1)
        self.assertIsInstance(tape, CausalTradeTape)
        self.assertEqual(tape.symbol, "BTCUSDT")
        self.assertEqual(tape.venue, "BINANCE_UM")
        self.assertEqual(tape.trades[0].agg_id, 42)

    def test_full_tape_rejects_duplicate_aggregate_ids(self):
        second = UM.copy()
        second[5] = "1760000000001"
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            parse_aggtrade_rows(
                [UM, second], market_type="um", symbol="BTCUSDT",
                venue="BINANCE_UM", timestamp_unit="ms",
            )


if __name__ == "__main__":
    unittest.main()
