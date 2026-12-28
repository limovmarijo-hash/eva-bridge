import unittest
from decimal import Decimal as D, localcontext
from eva_funding_fill_replay_v2 import *

class DecimalReplayTests(unittest.TestCase):
    def setUp(self):
        self.spec=[InstrumentSpec('X','BTCUSDT','0.0000000000001')]
        self.initial=[InitialPosition('X','BTCUSDT','0')]
    def settle(self, **kw):
        x=dict(venue='X',symbol='BTCUSDT',settlement_ms=1000,funding_rate='0.001',mark_price='100000')
        x.update(kw); return SettlementEvent(**x)
    def run_replay(self, fills, settlement=None, initial=None):
        return replay_funding_positions(self.spec, self.initial if initial is None else initial, fills, [settlement or self.settle()])
    def test_large_quantity_arithmetic_is_exact_and_context_isolated(self):
        amount = '999999999999999999999999999999.99'
        expected = '1999999999999999999999999999999.98'
        ini = [InitialPosition('X', 'BTCUSDT', amount)]
        fills = [FillEvent('X', 'BTCUSDT', 500, 1, amount)]
        with localcontext() as context:
            context.prec = 7
            r = self.run_replay(fills, self.settle(), ini)
            self.assertEqual(str(r[0]['signed_quantity_base']), expected)
            self.assertEqual(str(r[0]['cashflow_usd']), '-199999999999999999999999999999998.00000')
            self.assertEqual(context.prec, 7)

    def test_large_lot_divisibility_does_not_depend_on_decimal_context(self):
        amount = '999999999999999999999999999999.99'
        with localcontext() as context:
            context.prec = 7
            r = self.run_replay([], initial=[InitialPosition('X', 'BTCUSDT', amount)])
            self.assertEqual(str(r[0]['signed_quantity_base']), amount)
            self.assertEqual(context.prec, 7)

    def test_tiny_residual_is_not_zeroed(self):
        r=self.run_replay([FillEvent('X','BTCUSDT',500,1,'0.0000000000001')])
        self.assertEqual(r[0]['signed_quantity_base'],D('0.0000000000001'))
        self.assertEqual(r[0]['cashflow_usd'],D('-0.00000000001'))
    def test_reduce_only_tiny_overclose_rejected(self):
        ini=[InitialPosition('X','BTCUSDT','0.0000000000002')]
        fs=[FillEvent('X','BTCUSDT',500,1,'-0.0000000000003',True)]
        with self.assertRaises(ValueError): self.run_replay(fs,initial=ini)
    def test_exact_reduce_only_close_allowed(self):
        ini=[InitialPosition('X','BTCUSDT','0.0000000000002')]
        fs=[FillEvent('X','BTCUSDT',500,1,'-0.0000000000002',True)]
        self.assertEqual(self.run_replay(fs,initial=ini)[0]['signed_quantity_base'],D('0'))
    def test_float_rejected(self):
        with self.assertRaises(ValueError): self.run_replay([FillEvent('X','BTCUSDT',500,1,1e-13)])
    def test_bool_rejected(self):
        with self.assertRaises(ValueError): self.run_replay([FillEvent('X','BTCUSDT',500,1,True)])
    def test_lot_step_enforced(self):
        with self.assertRaises(ValueError): self.run_replay([FillEvent('X','BTCUSDT',500,1,'0.00000000000005')])
    def test_long_pays(self):
        ini=[InitialPosition('X','BTCUSDT','0.01')]
        self.assertEqual(self.run_replay([],initial=ini)[0]['cashflow_usd'],D('-1.00000'))
    def test_short_receives(self):
        ini=[InitialPosition('X','BTCUSDT','-0.01')]
        self.assertEqual(self.run_replay([],initial=ini)[0]['cashflow_usd'],D('1.00000'))
    def test_fill_at_settlement_rejected(self):
        with self.assertRaises(ValueError): self.run_replay([FillEvent('X','BTCUSDT',1000,1,'0.01')])
    def test_future_fill_excluded(self):
        r=self.run_replay([FillEvent('X','BTCUSDT',1001,1,'0.01')])
        self.assertEqual(r[0]['signed_quantity_base'],D('0'))
    def test_duplicate_fill_rejected(self):
        fs=[FillEvent('X','BTCUSDT',500,1,'0.01'),FillEvent('X','BTCUSDT',500,1,'0.01')]
        with self.assertRaises(ValueError): self.run_replay(fs)
    def test_negative_funding_reverses(self):
        ini=[InitialPosition('X','BTCUSDT','0.01')]
        self.assertEqual(self.run_replay([],self.settle(funding_rate='-0.001'),ini)[0]['cashflow_usd'],D('1.00000'))
    def test_missing_instrument_spec_rejected(self):
        with self.assertRaises(ValueError): replay_funding_positions([],self.initial,[],[self.settle()])


    def test_reduce_only_large_overclose_rejected_under_low_precision(self):
        amount = '999999999999999999999999999999.99'
        overclose = '-1000000000000000000000000000000.00'
        initial = [InitialPosition('X', 'BTCUSDT', amount)]
        fills = [FillEvent('X', 'BTCUSDT', 500, 1, overclose, True)]
        with localcontext() as context:
            context.prec = 7
            with self.assertRaises(ValueError):
                self.run_replay(fills, initial=initial)
            self.assertEqual(context.prec, 7)

if __name__ == '__main__': unittest.main()
