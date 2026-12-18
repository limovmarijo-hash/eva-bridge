import unittest
from eva_funding_position_replay_v1 import *

class FundingPositionReplayTests(unittest.TestCase):
    def setUp(self):
        self.s = FundingSettlement("BINANCE","BTCUSDT",1_000_000,0.001,100_000,8)
    def test_long_pays_positive_rate(self):
        r=resolve_funding_cashflows([self.s],[PositionState("BINANCE","BTCUSDT",900_000,0.01)])
        self.assertAlmostEqual(r[0]["cashflow_usd"],-1.0)
    def test_short_receives_positive_rate(self):
        r=resolve_funding_cashflows([self.s],[PositionState("BINANCE","BTCUSDT",900_000,-0.01)])
        self.assertAlmostEqual(r[0]["cashflow_usd"],1.0)
    def test_flat_position_zero(self):
        r=resolve_funding_cashflows([self.s],[PositionState("BINANCE","BTCUSDT",900_000,0.0)])
        self.assertEqual(r[0]["cashflow_usd"],0)
    def test_latest_prior_state_selected(self):
        r=resolve_funding_cashflows([self.s],[PositionState("BINANCE","BTCUSDT",800_000,0.01),PositionState("BINANCE","BTCUSDT",950_000,0.02)])
        self.assertAlmostEqual(r[0]["cashflow_usd"],-2.0)
    def test_future_state_not_used(self):
        r=resolve_funding_cashflows([self.s],[PositionState("BINANCE","BTCUSDT",900_000,0.01),PositionState("BINANCE","BTCUSDT",1_000_001,0.03)])
        self.assertAlmostEqual(r[0]["cashflow_usd"],-1.0)
    def test_same_timestamp_is_not_prior(self):
        with self.assertRaises(ValueError):
            resolve_funding_cashflows([self.s],[PositionState("BINANCE","BTCUSDT",1_000_000,0.01)])
    def test_stale_state_rejected(self):
        with self.assertRaises(ValueError):
            resolve_funding_cashflows([self.s],[PositionState("BINANCE","BTCUSDT",1,0.01)],max_state_age_ms=10)
    def test_cross_symbol_not_borrowed(self):
        with self.assertRaises(ValueError):
            resolve_funding_cashflows([self.s],[PositionState("BINANCE","SOLUSDT",900_000,0.01)])
    def test_duplicate_settlement_rejected(self):
        with self.assertRaises(ValueError):
            resolve_funding_cashflows([self.s,self.s],[PositionState("BINANCE","BTCUSDT",900_000,0.01)])
    def test_duplicate_position_timestamp_rejected(self):
        p=[PositionState("BINANCE","BTCUSDT",900_000,0.01),PositionState("BINANCE","BTCUSDT",900_000,0.02)]
        with self.assertRaises(ValueError): resolve_funding_cashflows([self.s],p)
    def test_invalid_nan_rejected(self):
        bad=FundingSettlement("BINANCE","BTCUSDT",1_000_000,float("nan"),100_000,8)
        with self.assertRaises(ValueError): resolve_funding_cashflows([bad],[PositionState("BINANCE","BTCUSDT",900_000,0.01)])
if __name__ == "__main__": unittest.main()
