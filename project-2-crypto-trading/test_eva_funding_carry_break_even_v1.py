import unittest
from eva_funding_carry_break_even_v1 import CarryGate

class FundingGateTests(unittest.TestCase):
    def test_liquid_example_three_intervals(self):
        # 5 bp fee + 10 bp slippage/impact per fill; 4 fills.
        g=CarryGate(10_000,20,15)
        self.assertAlmostEqual(g.total_round_trip_cost_usd,60)
        self.assertAlmostEqual(g.funding_usd_per_8h,20)
        self.assertAlmostEqual(g.break_even_8h_intervals,3)

    def test_illiquid_example_eleven_intervals(self):
        # 5 bp fee + 50 bp slippage/impact per fill; 4 fills.
        g=CarryGate(10_000,20,55)
        self.assertAlmostEqual(g.total_round_trip_cost_usd,220)
        self.assertAlmostEqual(g.break_even_8h_intervals,11)

    def test_required_spread(self):
        g=CarryGate(10_000,20,15)
        self.assertAlmostEqual(g.required_spread_bps(3),20)
        self.assertAlmostEqual(g.required_spread_bps(6),10)

    def test_realized_spread_path_not_constant_quote(self):
        g=CarryGate(10_000,20,15)
        self.assertAlmostEqual(g.gross_funding_usd([20,10,-5]),25)
        self.assertAlmostEqual(g.net_funding_only_usd([20,10,-5]),-35)

    def test_reject_invalid_inputs(self):
        with self.assertRaises(ValueError): CarryGate(0,20,15).validate()
        with self.assertRaises(ValueError): CarryGate(10_000,20,-1).validate()
        with self.assertRaises(ValueError): CarryGate(10_000,20,15).required_spread_bps(0)

if __name__ == "__main__":
    unittest.main()
