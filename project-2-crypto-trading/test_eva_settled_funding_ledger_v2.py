import unittest
from eva_settled_funding_ledger_v2 import FundingEvent, funding_cashflow_usd, build_ledger, net_funding_after_costs

class FundingLedgerV2Tests(unittest.TestCase):
    def e(self, **kw):
        base=dict(venue='A', symbol='BTCUSDT', settlement_ms=1000, funding_rate=.001,
                  mark_price=100000, position_sign=-1, quantity_base=.1, interval_hours=8)
        base.update(kw); return FundingEvent(**base)
    def test_linear_notional_uses_event_quantity_and_mark(self): self.assertAlmostEqual(funding_cashflow_usd(self.e()), 10)
    def test_long_pays_positive_rate(self): self.assertAlmostEqual(funding_cashflow_usd(self.e(position_sign=1)), -10)
    def test_negative_rate_reverses_cashflow(self): self.assertAlmostEqual(funding_cashflow_usd(self.e(funding_rate=-.001)), -10)
    def test_symbol_and_venue_events_keep_independent_sizes(self):
        rows=build_ledger([self.e(), self.e(venue='B', symbol='SOLUSDT', mark_price=200, quantity_base=5)])
        self.assertAlmostEqual(sum(x['cashflow_usd'] for x in rows), 11)
    def test_unequal_settlement_times_are_not_interpolated(self):
        rows=build_ledger([self.e(), self.e(settlement_ms=2000, interval_hours=4)])
        self.assertEqual([x['settlement_ms'] for x in rows], [1000,2000])
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError): build_ledger([self.e(), self.e()])
    def test_invalid_quantity_mark_and_rate_rejected(self):
        for event in [self.e(quantity_base=0), self.e(mark_price=float('nan')), self.e(funding_rate=float('inf'))]:
            with self.assertRaises(ValueError): funding_cashflow_usd(event)
    def test_execution_costs_separate(self):
        rows=build_ledger([self.e()]); self.assertAlmostEqual(net_funding_after_costs(rows, 12), -2)
    def test_invalid_cost_rejected(self):
        with self.assertRaises(ValueError): net_funding_after_costs([], float('nan'))

if __name__ == '__main__': unittest.main()
