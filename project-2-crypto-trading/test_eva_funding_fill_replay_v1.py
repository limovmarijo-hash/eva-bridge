import unittest
from eva_funding_fill_replay_v1 import *

class FillReplayTests(unittest.TestCase):
    def settle(self, **kw):
        d=dict(venue="X",symbol="BTCUSDT",settlement_ms=1000,funding_rate=.001,mark_price=100000)
        d.update(kw); return SettlementEvent(**d)
    def test_initial_long_pays(self):
        r=replay_funding_positions([InitialPosition("X","BTCUSDT",.01)],[],[self.settle()])
        self.assertAlmostEqual(r[0]["cashflow_usd"],-1)
    def test_initial_short_receives(self):
        r=replay_funding_positions([InitialPosition("X","BTCUSDT",-.01)],[],[self.settle()])
        self.assertAlmostEqual(r[0]["cashflow_usd"],1)
    def test_partial_buy_fills_accumulate(self):
        fs=[FillEvent("X","BTCUSDT",500,1,.004),FillEvent("X","BTCUSDT",600,2,.006)]
        r=replay_funding_positions([InitialPosition("X","BTCUSDT",0)],fs,[self.settle()])
        self.assertAlmostEqual(r[0]["signed_quantity_base"],.01)
    def test_future_fill_excluded(self):
        fs=[FillEvent("X","BTCUSDT",1001,1,.01)]
        r=replay_funding_positions([InitialPosition("X","BTCUSDT",0)],fs,[self.settle()])
        self.assertEqual(r[0]["signed_quantity_base"],0)
    def test_fill_at_settlement_rejected(self):
        fs=[FillEvent("X","BTCUSDT",1000,1,.01)]
        with self.assertRaises(ValueError):
            replay_funding_positions([InitialPosition("X","BTCUSDT",0)],fs,[self.settle()])
    def test_reduce_only_partial_close(self):
        fs=[FillEvent("X","BTCUSDT",500,1,-.004,True)]
        r=replay_funding_positions([InitialPosition("X","BTCUSDT",.01)],fs,[self.settle()])
        self.assertAlmostEqual(r[0]["signed_quantity_base"],.006)
    def test_reduce_only_cannot_reverse(self):
        fs=[FillEvent("X","BTCUSDT",500,1,-.02,True)]
        with self.assertRaises(ValueError):
            replay_funding_positions([InitialPosition("X","BTCUSDT",.01)],fs,[self.settle()])
    def test_duplicate_sequence_rejected(self):
        fs=[FillEvent("X","BTCUSDT",500,1,.01),FillEvent("X","BTCUSDT",500,1,.01)]
        with self.assertRaises(ValueError):
            replay_funding_positions([InitialPosition("X","BTCUSDT",0)],fs,[self.settle()])
    def test_missing_initial_position_rejected(self):
        with self.assertRaises(ValueError):
            replay_funding_positions([],[],[self.settle()])
    def test_symbol_isolation(self):
        fs=[FillEvent("X","SOLUSDT",500,1,1)]
        r=replay_funding_positions([InitialPosition("X","BTCUSDT",0),InitialPosition("X","SOLUSDT",2)],fs,[self.settle()])
        self.assertEqual(r[0]["signed_quantity_base"],0)
    def test_flat_position(self):
        fs=[FillEvent("X","BTCUSDT",500,1,.01),FillEvent("X","BTCUSDT",600,2,-.01)]
        r=replay_funding_positions([InitialPosition("X","BTCUSDT",0)],fs,[self.settle()])
        self.assertEqual(r[0]["cashflow_usd"],0)
    def test_negative_funding_reverses(self):
        r=replay_funding_positions([InitialPosition("X","BTCUSDT",.01)],[],[self.settle(funding_rate=-.001)])
        self.assertAlmostEqual(r[0]["cashflow_usd"],1)
    def test_duplicate_settlement_rejected(self):
        with self.assertRaises(ValueError):
            replay_funding_positions([InitialPosition("X","BTCUSDT",0)],[],[self.settle(),self.settle()])
    def test_invalid_nonfinite_fill_rejected(self):
        with self.assertRaises(ValueError):
            replay_funding_positions([InitialPosition("X","BTCUSDT",0)],[FillEvent("X","BTCUSDT",500,1,float("nan"))],[self.settle()])

if __name__ == "__main__": unittest.main()
