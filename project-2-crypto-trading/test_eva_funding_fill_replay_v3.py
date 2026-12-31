import unittest
from decimal import Decimal, localcontext

from eva_funding_fill_replay_v3 import (
    FillEventV3, InitialPositionV3, InstrumentSpecV3, SettlementEventV3,
    replay_funding_positions_v3,
)


class DecimalFundingReplayV3Tests(unittest.TestCase):
    def setUp(self):
        self.spec = InstrumentSpecV3("X", "BTCUSDT", "0.001", "1")
        self.position = InitialPositionV3("X", "BTCUSDT", "0.010")
        self.settlement = SettlementEventV3(
            "X", "BTCUSDT", 1000, "0.001", "100000"
        )

    def replay(self, positions=None, fills=(), settlements=None, specs=None):
        return replay_funding_positions_v3(
            [self.spec] if specs is None else specs,
            [self.position] if positions is None else positions,
            fills,
            [self.settlement] if settlements is None else settlements,
        )

    def test_long_and_short_cashflows_are_exact_decimal(self):
        self.assertEqual(self.replay()[0]["cashflow_usd"], Decimal("-1.000000"))
        short = self.replay(
            positions=[InitialPositionV3("X", "BTCUSDT", "-0.010")]
        )[0]
        self.assertEqual(short["cashflow_usd"], Decimal("1.000000"))

    def test_exact_lot_close_and_one_lot_overclose(self):
        closed = self.replay(fills=[
            FillEventV3("X", "BTCUSDT", 500, 1, "-0.010", True)
        ])[0]
        self.assertEqual(closed["signed_quantity_contracts"], Decimal("0.000"))
        with self.assertRaisesRegex(ValueError, "reduce-only"):
            self.replay(
                positions=[InitialPositionV3("X", "BTCUSDT", "0.002")],
                fills=[FillEventV3("X", "BTCUSDT", 500, 1, "-0.003", True)],
            )

    def test_sub_picounit_position_is_not_snapped_to_zero(self):
        spec = InstrumentSpecV3(
            "X", "BTCUSDT", "0.000000000000001", "1"
        )
        position = InitialPositionV3("X", "BTCUSDT", "0.000000000000002")
        settlement = SettlementEventV3(
            "X", "BTCUSDT", 1000, "0.01", "100000"
        )
        row = self.replay(positions=[position], settlements=[settlement], specs=[spec])[0]
        self.assertEqual(
            row["signed_quantity_contracts"], Decimal("0.000000000000002")
        )
        self.assertEqual(row["cashflow_usd"], Decimal("-0.000000000002000000"))

    def test_lot_validation_and_arithmetic_ignore_caller_precision(self):
        amount = "999999999999999999999999999999.99"
        expected = "1999999999999999999999999999999.98"
        spec = InstrumentSpecV3("X", "BTCUSDT", "0.01", "1")
        initial = InitialPositionV3("X", "BTCUSDT", amount)
        fill = FillEventV3("X", "BTCUSDT", 500, 1, amount)
        with localcontext() as context:
            context.prec = 7
            row = self.replay(
                positions=[initial], fills=[fill], specs=[spec]
            )[0]
            self.assertEqual(str(row["signed_quantity_contracts"]), expected)
            self.assertEqual(
                str(row["cashflow_usd"]),
                "-199999999999999999999999999999998.00000",
            )
            self.assertEqual(context.prec, 7)

    def test_exact_arithmetic_ignores_caller_exponent_bounds(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "1", "1")
        initial = InitialPositionV3("X", "BTCUSDT", "1E+20")
        fill = FillEventV3("X", "BTCUSDT", 500, 1, "1E+20")
        settlement = SettlementEventV3("X", "BTCUSDT", 1000, "1E-20", "1")
        with localcontext() as context:
            context.prec = 7
            context.Emax = 10
            context.Emin = -10
            row = self.replay(
                positions=[initial], fills=[fill], specs=[spec],
                settlements=[settlement],
            )[0]
            self.assertEqual(row["signed_quantity_contracts"], Decimal("2E+20"))
            self.assertEqual(row["cashflow_usd"], Decimal("-2.00000000000000000000"))
            self.assertEqual(context.prec, 7)
            self.assertEqual(context.Emax, 10)
            self.assertEqual(context.Emin, -10)

    def test_exact_arithmetic_handles_wide_exponent_gap_under_narrow_caller_bounds(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "1E-100", "1E-50")
        initial = InitialPositionV3("X", "BTCUSDT", "1E+50")
        fill = FillEventV3("X", "BTCUSDT", 500, 1, "1E-50")
        settlement = SettlementEventV3("X", "BTCUSDT", 1000, "1E-50", "1E+50")
        expected_quantity = Decimal("1." + "0" * 99 + "1E+50")
        expected_cashflow = Decimal("-1." + "0" * 99 + "1")
        with localcontext() as context:
            context.prec = 6
            context.Emax = 10
            context.Emin = -10
            row = self.replay(
                positions=[initial], fills=[fill], specs=[spec],
                settlements=[settlement],
            )[0]
            self.assertEqual(row["signed_quantity_contracts"], expected_quantity)
            self.assertEqual(row["cashflow_usd"], expected_cashflow)
            self.assertEqual(context.prec, 6)
            self.assertEqual(context.Emax, 10)
            self.assertEqual(context.Emin, -10)

    def test_exact_cancellation_preserves_tiny_residual_under_narrow_context(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "1E-100", "1E-50")
        initial = InitialPositionV3("X", "BTCUSDT", "1E+50")
        fills = [
            FillEventV3("X", "BTCUSDT", 500, 1, "-1E+50"),
            FillEventV3("X", "BTCUSDT", 500, 2, "1E-50"),
        ]
        settlement = SettlementEventV3(
            "X", "BTCUSDT", 1000, "1E-50", "1E+50"
        )
        with localcontext() as context:
            context.prec = 6
            context.Emax = 10
            context.Emin = -10
            row = self.replay(
                positions=[initial], fills=fills, specs=[spec],
                settlements=[settlement],
            )[0]
            self.assertEqual(row["signed_quantity_contracts"], Decimal("1E-50"))
            self.assertEqual(row["signed_quantity_base"], Decimal("1E-100"))
            self.assertEqual(row["cashflow_usd"], Decimal("-1E-100"))
            self.assertEqual(context.prec, 6)
            self.assertEqual(context.Emax, 10)
            self.assertEqual(context.Emin, -10)

    def test_large_reduce_only_overclose_is_rejected_under_low_precision(self):
        amount = "999999999999999999999999999999.99"
        overclose = "-1000000000000000000000000000000.00"
        spec = InstrumentSpecV3("X", "BTCUSDT", "0.01", "1")
        initial = InitialPositionV3("X", "BTCUSDT", amount)
        fill = FillEventV3("X", "BTCUSDT", 500, 1, overclose, True)
        with localcontext() as context:
            context.prec = 7
            with self.assertRaisesRegex(ValueError, "reduce-only"):
                self.replay(positions=[initial], fills=[fill], specs=[spec])
            self.assertEqual(context.prec, 7)

    def test_contract_multiplier_converts_contracts_to_base_quantity(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "1", "0.001")
        position = InitialPositionV3("X", "BTCUSDT", "10")
        settlement = SettlementEventV3("X", "BTCUSDT", 1000, "0.01", "100000")
        row = self.replay(
            positions=[position], specs=[spec], settlements=[settlement]
        )[0]
        self.assertEqual(row["signed_quantity_base"], Decimal("0.010"))
        self.assertEqual(row["cashflow_usd"], Decimal("-10.000000"))

    def test_float_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "float/bool rejected"):
            self.replay(positions=[InitialPositionV3("X", "BTCUSDT", 0.01)])

    def test_off_step_initial_and_fill_quantities_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "quantity step"):
            self.replay(positions=[InitialPositionV3("X", "BTCUSDT", "0.0015")])
        with self.assertRaisesRegex(ValueError, "quantity step"):
            self.replay(fills=[FillEventV3("X", "BTCUSDT", 500, 1, "0.0005")])

    def test_fills_without_explicit_initial_position_are_rejected_even_without_settlements(self):
        fill = FillEventV3("X", "BTCUSDT", 500, 1, "0.001")
        with self.assertRaisesRegex(ValueError, "missing explicit initial position"):
            self.replay(positions=[], fills=[fill], settlements=[])

    def test_each_filled_instrument_requires_its_own_initial_position_without_settlements(self):
        second_spec = InstrumentSpecV3("Y", "ETHUSDT", "0.01", "0.01")
        fills = [
            FillEventV3("X", "BTCUSDT", 500, 1, "0.001"),
            FillEventV3("Y", "ETHUSDT", 600, 1, "0.01"),
        ]
        with self.assertRaisesRegex(ValueError, "missing explicit initial position"):
            self.replay(
                positions=[self.position],
                fills=fills,
                settlements=[],
                specs=[self.spec, second_spec],
            )

    def test_settlement_order_duplicates_and_missing_specs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "ordering ambiguous"):
            self.replay(fills=[FillEventV3("X", "BTCUSDT", 1000, 1, "0.001")])
        duplicate = [
            FillEventV3("X", "BTCUSDT", 500, 1, "0.001"),
            FillEventV3("X", "BTCUSDT", 500, 1, "0.001"),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate fill sequence"):
            self.replay(fills=duplicate)
        with self.assertRaisesRegex(ValueError, "instrument specification"):
            replay_funding_positions_v3([], [self.position], [], [self.settlement])

    def test_each_settlement_replays_only_prior_fills_from_initial_state(self):
        fills = [
            FillEventV3("X", "BTCUSDT", 1500, 1, "0.001"),
            FillEventV3("X", "BTCUSDT", 1750, 2, "0.001"),
        ]
        later = SettlementEventV3("X", "BTCUSDT", 2000, "0.001", "100000")
        rows = self.replay(fills=fills, settlements=[self.settlement, later])
        self.assertEqual(rows[0]["signed_quantity_contracts"], Decimal("0.010"))
        self.assertEqual(rows[1]["signed_quantity_contracts"], Decimal("0.012"))
        self.assertEqual([row["applied_fill_count"] for row in rows], [0, 2])


    def test_fill_replay_is_independent_of_input_iteration_order(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "1E-100", "1E-50")
        initial = InitialPositionV3("X", "BTCUSDT", "1E+50")
        settlement = SettlementEventV3(
            "X", "BTCUSDT", 1000, "1E-50", "1E+50"
        )
        # Sequence 1 must be applied before sequence 2 even when the iterable
        # presents the events in reverse order.
        first = FillEventV3("X", "BTCUSDT", 500, 1, "-1E+50")
        second = FillEventV3("X", "BTCUSDT", 500, 2, "1E-50")
        ordered = self.replay(
            positions=[initial], fills=[first, second],
            settlements=[settlement], specs=[spec],
        )[0]
        reversed_input = self.replay(
            positions=[initial], fills=[second, first],
            settlements=[settlement], specs=[spec],
        )[0]
        self.assertEqual(
            reversed_input["signed_quantity_contracts"],
            Decimal("1E-50"),
        )
        self.assertEqual(
            reversed_input["signed_quantity_base"], Decimal("1E-100")
        )
        self.assertEqual(reversed_input["cashflow_usd"], Decimal("-1E-100"))
        self.assertEqual(reversed_input, ordered)


    def test_reduce_only_short_position_is_symmetric_and_never_reverses(self):
        short = InitialPositionV3("X", "BTCUSDT", "-0.010")
        partial = self.replay(
            positions=[short],
            fills=[FillEventV3("X", "BTCUSDT", 500, 1, "0.004", True)],
        )[0]
        self.assertEqual(partial["signed_quantity_contracts"], Decimal("-0.006"))

        closed = self.replay(
            positions=[short],
            fills=[FillEventV3("X", "BTCUSDT", 500, 1, "0.010", True)],
        )[0]
        self.assertEqual(closed["signed_quantity_contracts"], Decimal("-0.000"))

        with self.assertRaisesRegex(ValueError, "reduce-only"):
            self.replay(
                positions=[short],
                fills=[FillEventV3("X", "BTCUSDT", 500, 1, "-0.001", True)],
            )
        with self.assertRaisesRegex(ValueError, "reduce-only"):
            self.replay(
                positions=[short],
                fills=[FillEventV3("X", "BTCUSDT", 500, 1, "0.011", True)],
            )


    def test_short_reduce_only_close_preserves_short_funding_sign(self):
        short = InitialPositionV3("X", "BTCUSDT", "-0.010")
        settlement = SettlementEventV3(
            "X", "BTCUSDT", 1000, "0.001", "100000"
        )
        row = self.replay(
            positions=[short],
            fills=[FillEventV3("X", "BTCUSDT", 500, 1, "0.004", True)],
            settlements=[settlement],
        )[0]
        self.assertEqual(row["signed_quantity_contracts"], Decimal("-0.006"))
        self.assertEqual(row["signed_quantity_base"], Decimal("-0.006"))
        self.assertEqual(row["cashflow_usd"], Decimal("0.600000"))


    def test_short_reduce_only_funding_respects_contract_multiplier(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "0.001", "0.01")
        short = InitialPositionV3("X", "BTCUSDT", "-1.000")
        partial_close = FillEventV3("X", "BTCUSDT", 500, 1, "0.400", True)
        settlement = SettlementEventV3(
            "X", "BTCUSDT", 1000, "0.001", "100000"
        )
        row = self.replay(
            positions=[short],
            fills=[partial_close],
            settlements=[settlement],
            specs=[spec],
        )[0]
        self.assertEqual(row["signed_quantity_contracts"], Decimal("-0.600"))
        self.assertEqual(row["signed_quantity_base"], Decimal("-0.00600"))
        self.assertEqual(row["cashflow_usd"], Decimal("0.60000000"))


    def test_short_reduce_only_fill_changes_only_later_funding_settlements(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "0.001", "0.01")
        short = InitialPositionV3("X", "BTCUSDT", "-1.000")
        partial_close = FillEventV3("X", "BTCUSDT", 1500, 1, "0.400", True)
        before_close = SettlementEventV3(
            "X", "BTCUSDT", 1000, "0.001", "100000"
        )
        after_close = SettlementEventV3(
            "X", "BTCUSDT", 2000, "0.001", "100000"
        )
        rows = self.replay(
            positions=[short],
            fills=[partial_close],
            settlements=[after_close, before_close],
            specs=[spec],
        )
        self.assertEqual(
            [row["settlement_ms"] for row in rows], [1000, 2000]
        )
        self.assertEqual(
            [row["signed_quantity_contracts"] for row in rows],
            [Decimal("-1.000"), Decimal("-0.600")],
        )
        self.assertEqual(
            [row["signed_quantity_base"] for row in rows],
            [Decimal("-0.01000"), Decimal("-0.00600")],
        )
        self.assertEqual(
            [row["cashflow_usd"] for row in rows],
            [Decimal("1.00000000"), Decimal("0.60000000")],
        )
        self.assertEqual(
            [row["applied_fill_count"] for row in rows], [0, 1]
        )


    def test_long_reduce_only_fill_changes_only_later_funding_settlements(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "0.001", "0.01")
        long = InitialPositionV3("X", "BTCUSDT", "1.000")
        partial_close = FillEventV3("X", "BTCUSDT", 1500, 1, "-0.400", True)
        before_close = SettlementEventV3(
            "X", "BTCUSDT", 1000, "0.001", "100000"
        )
        after_close = SettlementEventV3(
            "X", "BTCUSDT", 2000, "0.001", "100000"
        )
        rows = self.replay(
            positions=[long],
            fills=[partial_close],
            settlements=[after_close, before_close],
            specs=[spec],
        )
        self.assertEqual(
            [row["settlement_ms"] for row in rows], [1000, 2000]
        )
        self.assertEqual(
            [row["signed_quantity_contracts"] for row in rows],
            [Decimal("1.000"), Decimal("0.600")],
        )
        self.assertEqual(
            [row["signed_quantity_base"] for row in rows],
            [Decimal("0.01000"), Decimal("0.00600")],
        )
        self.assertEqual(
            [row["cashflow_usd"] for row in rows],
            [Decimal("-1.00000000"), Decimal("-0.60000000")],
        )
        self.assertEqual(
            [row["applied_fill_count"] for row in rows], [0, 1]
        )


    def test_fill_at_exact_funding_settlement_timestamp_is_rejected(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "0.001", "0.01")
        short = InitialPositionV3("X", "BTCUSDT", "-1.000")
        boundary_fill = FillEventV3("X", "BTCUSDT", 2000, 1, "0.400", True)
        boundary_settlement = SettlementEventV3(
            "X", "BTCUSDT", 2000, "0.001", "100000"
        )
        with self.assertRaisesRegex(ValueError, "fill timestamp equals settlement"):
            self.replay(
                positions=[short],
                fills=[boundary_fill],
                settlements=[boundary_settlement],
                specs=[spec],
            )



    def test_long_fill_at_exact_funding_settlement_timestamp_is_rejected(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "0.001", "0.01")
        long = InitialPositionV3("X", "BTCUSDT", "1.000")
        boundary_fill = FillEventV3("X", "BTCUSDT", 2000, 1, "-0.400", True)
        boundary_settlement = SettlementEventV3(
            "X", "BTCUSDT", 2000, "0.001", "100000"
        )
        with self.assertRaisesRegex(ValueError, "fill timestamp equals settlement"):
            self.replay(
                positions=[long],
                fills=[boundary_fill],
                settlements=[boundary_settlement],
                specs=[spec],
            )




    def test_long_reduce_only_multiple_partial_fills_accumulate_across_settlements(self):
        spec = InstrumentSpecV3("X", "BTCUSDT", "0.001", "0.01")
        long = InitialPositionV3("X", "BTCUSDT", "1.000")
        fills = [
            FillEventV3("X", "BTCUSDT", 1100, 1, "-0.200", True),
            FillEventV3("X", "BTCUSDT", 1500, 2, "-0.300", True),
        ]
        settlements = [
            SettlementEventV3("X", "BTCUSDT", 2000, "0.001", "100000"),
            SettlementEventV3("X", "BTCUSDT", 1200, "0.001", "100000"),
            SettlementEventV3("X", "BTCUSDT", 1000, "0.001", "100000"),
            SettlementEventV3("X", "BTCUSDT", 1600, "0.001", "100000"),
        ]
        rows = self.replay(
            positions=[long],
            fills=fills,
            settlements=settlements,
            specs=[spec],
        )
        self.assertEqual(
            [row["settlement_ms"] for row in rows],
            [1000, 1200, 1600, 2000],
        )
        self.assertEqual(
            [row["signed_quantity_contracts"] for row in rows],
            [Decimal("1.000"), Decimal("0.800"), Decimal("0.500"), Decimal("0.500")],
        )
        self.assertEqual(
            [row["signed_quantity_base"] for row in rows],
            [Decimal("0.01000"), Decimal("0.00800"), Decimal("0.00500"), Decimal("0.00500")],
        )
        self.assertEqual(
            [row["cashflow_usd"] for row in rows],
            [
                Decimal("-1.00000000"),
                Decimal("-0.80000000"),
                Decimal("-0.50000000"),
                Decimal("-0.50000000"),
            ],
        )
        self.assertEqual(
            [row["applied_fill_count"] for row in rows],
            [0, 1, 2, 2],
        )


    def test_multiple_instruments_at_same_settlement_are_isolated_and_sorted(self):
        specs = [
            InstrumentSpecV3("Y", "ETHUSDT", "0.005", "0.1"),
            InstrumentSpecV3("X", "BTCUSDT", "0.001", "0.01"),
        ]
        positions = [
            InitialPositionV3("Y", "ETHUSDT", "-0.020"),
            InitialPositionV3("X", "BTCUSDT", "0.010"),
        ]
        fills = [
            FillEventV3("Y", "ETHUSDT", 600, 1, "0.005", True),
            FillEventV3("X", "BTCUSDT", 500, 1, "-0.002", True),
        ]
        settlements = [
            SettlementEventV3("Y", "ETHUSDT", 1000, "0.001", "1000"),
            SettlementEventV3("X", "BTCUSDT", 1000, "0.001", "1000"),
        ]
        rows = self.replay(
            positions=positions,
            fills=fills,
            settlements=settlements,
            specs=specs,
        )
        self.assertEqual(
            [(row["venue"], row["symbol"]) for row in rows],
            [("X", "BTCUSDT"), ("Y", "ETHUSDT")],
        )
        self.assertEqual(
            [row["signed_quantity_contracts"] for row in rows],
            [Decimal("0.008"), Decimal("-0.015")],
        )
        self.assertEqual(
            [row["signed_quantity_base"] for row in rows],
            [Decimal("0.00008"), Decimal("-0.0015")],
        )
        self.assertEqual(
            [row["cashflow_usd"] for row in rows],
            [Decimal("-0.00008000"), Decimal("0.0015000")],
        )
        self.assertEqual([row["applied_fill_count"] for row in rows], [1, 1])



    def test_interleaved_multi_instrument_settlements_replay_only_each_instruments_prior_fills(self):
        specs = [
            InstrumentSpecV3("Y", "ETHUSDT", "0.005", "0.1"),
            InstrumentSpecV3("X", "BTCUSDT", "0.001", "0.01"),
        ]
        positions = [
            InitialPositionV3("Y", "ETHUSDT", "-0.020"),
            InitialPositionV3("X", "BTCUSDT", "0.010"),
        ]
        fills = [
            FillEventV3("Y", "ETHUSDT", 1250, 1, "0.005", True),
            FillEventV3("X", "BTCUSDT", 1500, 1, "-0.002", True),
        ]
        settlements = [
            SettlementEventV3("Y", "ETHUSDT", 2000, "0.001", "1000"),
            SettlementEventV3("X", "BTCUSDT", 1000, "0.001", "1000"),
            SettlementEventV3("Y", "ETHUSDT", 1000, "0.001", "1000"),
            SettlementEventV3("X", "BTCUSDT", 2000, "0.001", "1000"),
        ]
        rows = self.replay(
            positions=positions,
            fills=fills,
            settlements=settlements,
            specs=specs,
        )
        self.assertEqual(
            [(row["settlement_ms"], row["venue"], row["symbol"]) for row in rows],
            [
                (1000, "X", "BTCUSDT"),
                (1000, "Y", "ETHUSDT"),
                (2000, "X", "BTCUSDT"),
                (2000, "Y", "ETHUSDT"),
            ],
        )
        self.assertEqual(
            [row["signed_quantity_contracts"] for row in rows],
            [Decimal("0.010"), Decimal("-0.020"), Decimal("0.008"), Decimal("-0.015")],
        )
        self.assertEqual(
            [row["signed_quantity_base"] for row in rows],
            [Decimal("0.00010"), Decimal("-0.0020"), Decimal("0.00008"), Decimal("-0.0015")],
        )
        self.assertEqual(
            [row["cashflow_usd"] for row in rows],
            [
                Decimal("-0.00010000"),
                Decimal("0.0020000"),
                Decimal("-0.00008000"),
                Decimal("0.0015000"),
            ],
        )
        self.assertEqual(
            [row["applied_fill_count"] for row in rows], [0, 0, 1, 1]
        )



    def test_same_timestamp_fill_sequences_are_scoped_to_each_instrument(self):
        specs = [
            InstrumentSpecV3("Y", "ETHUSDT", "0.005", "0.1"),
            InstrumentSpecV3("X", "BTCUSDT", "0.001", "0.01"),
        ]
        positions = [
            InitialPositionV3("Y", "ETHUSDT", "-0.020"),
            InitialPositionV3("X", "BTCUSDT", "0.010"),
        ]
        # Sequence 1 at the same timestamp is valid independently for each
        # venue/symbol identity; input order must not couple the instruments.
        fills = [
            FillEventV3("Y", "ETHUSDT", 1500, 1, "0.005"),
            FillEventV3("X", "BTCUSDT", 1500, 1, "-0.002"),
        ]
        settlements = [
            SettlementEventV3("Y", "ETHUSDT", 2000, "0.001", "1000"),
            SettlementEventV3("X", "BTCUSDT", 2000, "0.001", "1000"),
        ]
        rows = self.replay(
            positions=positions,
            fills=fills,
            settlements=settlements,
            specs=specs,
        )
        self.assertEqual(
            [(row["venue"], row["symbol"]) for row in rows],
            [("X", "BTCUSDT"), ("Y", "ETHUSDT")],
        )
        self.assertEqual(
            [row["signed_quantity_contracts"] for row in rows],
            [Decimal("0.008"), Decimal("-0.015")],
        )
        self.assertEqual(
            [row["signed_quantity_base"] for row in rows],
            [Decimal("0.00008"), Decimal("-0.0015")],
        )
        self.assertEqual(
            [row["cashflow_usd"] for row in rows],
            [Decimal("-0.000080"), Decimal("0.0015000")],
        )
        self.assertEqual([row["applied_fill_count"] for row in rows], [1, 1])



    def test_fill_sequence_duplicate_uses_normalized_instrument_identity(self):
        # Venue/symbol whitespace and case normalize to the same instrument.
        fills = [
            FillEventV3("X", "BTCUSDT", 500, 7, "0.001"),
            FillEventV3(" x ", " btcusdt ", 500, 7, "0.001"),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate fill sequence"):
            self.replay(fills=fills, settlements=[])


    def test_same_fill_sequence_is_valid_at_distinct_timestamps_after_identity_normalization(self):
        # Sequence numbers are unique per normalized instrument and event time,
        # not globally across the instrument's entire history.
        fills = [
            FillEventV3(" x ", " btcusdt ", 1500, 1, "0.001"),
            FillEventV3("X", "BTCUSDT", 500, 1, "-0.002"),
        ]
        settlements = [
            SettlementEventV3("X", "BTCUSDT", 1000, "0.001", "100000"),
            SettlementEventV3("X", "BTCUSDT", 2000, "0.001", "100000"),
        ]
        rows = self.replay(fills=fills, settlements=settlements)
        self.assertEqual(
            [(row["settlement_ms"], row["venue"], row["symbol"]) for row in rows],
            [(1000, "X", "BTCUSDT"), (2000, "X", "BTCUSDT")],
        )
        self.assertEqual(
            [row["signed_quantity_contracts"] for row in rows],
            [Decimal("0.008"), Decimal("0.009")],
        )
        self.assertEqual([row["applied_fill_count"] for row in rows], [1, 2])




    def test_numeric_sequence_order_precedes_reduce_only_close(self):
        # Numeric sequence 2 must execute before 10 even when the input is
        # reversed. The reduce-only close is valid only after the opening fill.
        fills = [
            FillEventV3("X", "BTCUSDT", 500, 10, "-0.007", True),
            FillEventV3("X", "BTCUSDT", 500, 2, "0.002"),
        ]
        row = self.replay(
            positions=[InitialPositionV3("X", "BTCUSDT", "0.005")],
            fills=fills,
            settlements=[SettlementEventV3("X", "BTCUSDT", 1000, "0.001", "100000")],
        )[0]
        self.assertEqual(row["signed_quantity_contracts"], Decimal("0.000"))
        self.assertEqual(row["applied_fill_count"], 2)



    def test_fill_sequence_requires_nonnegative_integer_and_accepts_zero(self):
        zero_sequence = self.replay(
            fills=[FillEventV3("X", "BTCUSDT", 500, 0, "0.001")]
        )[0]
        self.assertEqual(zero_sequence["signed_quantity_contracts"], Decimal("0.011"))
        self.assertEqual(zero_sequence["applied_fill_count"], 1)

        for invalid_sequence in (-1, True, 1.0, "1", None):
            with self.subTest(sequence=invalid_sequence):
                with self.assertRaisesRegex(ValueError, "invalid fill sequence"):
                    self.replay(
                        fills=[
                            FillEventV3(
                                "X", "BTCUSDT", 500, invalid_sequence, "0.001"
                            )
                        ]
                    )

if __name__ == "__main__":
    unittest.main()



    def test_arbitrary_precision_fill_sequences_keep_numeric_order(self):
        lower_sequence = 10 ** 200
        higher_sequence = lower_sequence + 1
        row = self.replay(
            positions=[InitialPositionV3("X", "BTCUSDT", "0.001")],
            fills=[
                # Deliberately reverse input order: numeric ordering must apply
                # the add before the reduce-only close, even above 64-bit range.
                FillEventV3("X", "BTCUSDT", 500, higher_sequence, "-0.001", True),
                FillEventV3("X", "BTCUSDT", 500, lower_sequence, "0.001"),
            ],
        )[0]
        self.assertEqual(row["signed_quantity_contracts"], Decimal("0.001"))
        self.assertEqual(row["applied_fill_count"], 2)
