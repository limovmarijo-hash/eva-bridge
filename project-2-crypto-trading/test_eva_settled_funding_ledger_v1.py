import unittest
from eva_settled_funding_ledger_v1 import FundingEvent, cashflow_usd, ledger, net_after_execution_costs

class SettledFundingLedgerTests(unittest.TestCase):
    def test_matched_positive_differential(self):
        events=[FundingEvent("A","BTCUSDT",1000,.001,100,8),FundingEvent("B","BTCUSDT",1000,.0002,100,8)]
        rows=ledger({"A":10000,"B":10000},{"A":-1,"B":1},events)
        self.assertAlmostEqual(sum(x[3] for x in rows),8)

    def test_negative_differential_is_loss(self):
        events=[FundingEvent("A","BTCUSDT",1000,-.0002,100,8),FundingEvent("B","BTCUSDT",1000,.0001,100,8)]
        rows=ledger({"A":10000,"B":10000},{"A":-1,"B":1},events)
        self.assertAlmostEqual(sum(x[3] for x in rows),-3)

    def test_unequal_intervals_are_not_synthetically_aligned(self):
        events=[FundingEvent("A","BTCUSDT",1000,.001,100,8),FundingEvent("B","BTCUSDT",2000,.0002,100,4)]
        rows=ledger({"A":10000,"B":10000},{"A":-1,"B":1},events)
        self.assertEqual([x[0] for x in rows],[1000,2000])

    def test_wrong_symbol_rejected(self):
        with self.assertRaises(ValueError):
            ledger({"A":10000},{"A":-1},[FundingEvent("A","ETHUSDT",1000,.001,100,8)])

    def test_duplicate_settlement_rejected(self):
        e=FundingEvent("A","BTCUSDT",1000,.001,100,8)
        with self.assertRaises(ValueError):
            ledger({"A":10000},{"A":-1},[e,e])

    def test_position_sign_and_costs(self):
        self.assertEqual(cashflow_usd(10000,-1,.001),10)
        self.assertEqual(cashflow_usd(10000,1,.001),-10)
        rows=[(1000,"A","BTCUSDT",10)]
        self.assertEqual(net_after_execution_costs(rows,12),-2)

    def test_nonfinite_inputs_rejected(self):
        with self.assertRaises(ValueError): cashflow_usd(10000,-1,float("nan"))

if __name__ == "__main__":
    unittest.main()
