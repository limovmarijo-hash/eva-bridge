import unittest
from decimal import Decimal

from eva_funding_fill_replay_v2 import (
    FillEvent, InitialPosition, InstrumentSpec, SettlementEvent,
    replay_funding_positions_v2,
)


class DecimalFundingReplayV2Tests(unittest.TestCase):
    def setUp(self):
        self.spec = InstrumentSpec("X", "BTCUSDT", Decimal("0.001"), Decimal("1"))
        self.position = InitialPosition("X", "BTCUSDT", Decimal("0.010"))
        self.settlement = SettlementEvent(
            "X", "BTCUSDT", 1000, Decimal("0.001"), Decimal("100000")
        )

    def replay(self, positions=None, fills=(), settlements=None, specs=None):
        return replay_funding_positions_v2(
            [self.spec] if specs is None else specs,
            [self.position] if positions is None else positions,
            fills,
            [self.settlement] if settlements is None else settlements,
        )

    def test_long_and_short_cashflows_are_exact_decimal(self):
        long_row = self.replay()[0]
        short_row = self.replay(
            positions=[InitialPosition("X", "BTCUSDT", Decimal("-0.010"))]
        )[0]
        self.assertEqual(long_row["cashflow_usd"], Decimal("-1.000000"))
        self.assertEqual(short_row["cashflow_usd"], Decimal("1.000000"))

    def test_one_lot_reduce_only_close_reaches_exact_zero(self):
        row = self.replay(fills=[
            FillEvent("X", "BTCUSDT", 500, 1, Decimal("-0.010"), True)
        ])[0]
        self.assertEqual(row["signed_quantity_contracts"], Decimal("0.000"))
        self.assertEqual(row["cashflow_usd"], Decimal("0.000000"))

    def test_one_lot_overclose_is_rejected_without_float_epsilon(self):
        with self.assertRaisesRegex(ValueError, "reduce-only"):
            self.replay(
                positions=[InitialPosition("X", "BTCUSDT", Decimal("0.002"))],
                fills=[FillEvent("X", "BTCUSDT", 500, 1, Decimal("-0.003"), True)],
            )

    def test_sub_picounit_position_is_not_snapped_to_zero(self):
        spec = InstrumentSpec(
            "X", "BTCUSDT", Decimal("0.000000000000001"), Decimal("1")
        )
        position = InitialPosition(
            "X", "BTCUSDT", Decimal("0.000000000000002")
        )
        settlement = SettlementEvent(
            "X", "BTCUSDT", 1000, Decimal("0.01"), Decimal("100000")
        )
        row = self.replay(positions=[position], settlements=[settlement], specs=[spec])[0]
        self.assertEqual(
            row["signed_quantity_contracts"], Decimal("0.000000000000002")
        )
        self.assertEqual(row["cashflow_usd"], Decimal("-0.000000000002000000"))

    def test_initial_and_fill_quantities_must_match_instrument_step(self):
        with self.assertRaisesRegex(ValueError, "quantity step"):
            self.replay(
                positions=[InitialPosition("X", "BTCUSDT", Decimal("0.0015"))]
            )
        with self.assertRaisesRegex(ValueError, "quantity step"):
            self.replay(fills=[
                FillEvent("X", "BTCUSDT", 500, 1, Decimal("0.0005"))
            ])

    def test_contract_multiplier_converts_contracts_to_base_quantity(self):
        spec = InstrumentSpec(
            "X", "BTCUSDT", Decimal("1"), Decimal("0.001")
        )
        position = InitialPosition("X", "BTCUSDT", Decimal("10"))
        row = self.replay(
            positions=[position], specs=[spec],
            settlements=[SettlementEvent(
                "X", "BTCUSDT", 1000, Decimal("0.01"), Decimal("100000")
            )],
        )[0]
        self.assertEqual(row["signed_quantity_base"], Decimal("0.010"))
        self.assertEqual(row["cashflow_usd"], Decimal("-10.000000"))

    def test_float_inputs_are_rejected_instead_of_silently_rounded(self):
        with self.assertRaisesRegex(ValueError, "floats are rejected"):
            self.replay(
                positions=[InitialPosition("X", "BTCUSDT", 0.01)]
            )

    def test_fill_at_settlement_and_duplicate_sequences_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "ordering ambiguous"):
            self.replay(fills=[
                FillEvent("X", "BTCUSDT", 1000, 1, Decimal("0.001"))
            ])
        duplicate = [
            FillEvent("X", "BTCUSDT", 500, 1, Decimal("0.001")),
            FillEvent("X", "BTCUSDT", 500, 1, Decimal("0.001")),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate fill sequence"):
            self.replay(fills=duplicate)

    def test_each_settlement_replays_all_prior_fills_from_initial_state(self):
        fills = [
            FillEvent("X", "BTCUSDT", 1500, 1, Decimal("0.001")),
            FillEvent("X", "BTCUSDT", 1750, 2, Decimal("0.001")),
        ]
        later = SettlementEvent(
            "X", "BTCUSDT", 2000, Decimal("0.001"), Decimal("100000")
        )
        rows = self.replay(fills=fills, settlements=[self.settlement, later])
        self.assertEqual(rows[0]["signed_quantity_contracts"], Decimal("0.010"))
        self.assertEqual(rows[1]["signed_quantity_contracts"], Decimal("0.012"))
        self.assertEqual(rows[0]["applied_fill_count"], 0)
        self.assertEqual(rows[1]["applied_fill_count"], 2)

    def test_missing_spec_or_initial_position_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "instrument specification"):
            replay_funding_positions_v2([], [self.position], [], [self.settlement])
        with self.assertRaisesRegex(ValueError, "initial position"):
            replay_funding_positions_v2([self.spec], [], [], [self.settlement])


if __name__ == "__main__":
    unittest.main()
