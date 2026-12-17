import unittest
from decimal import Decimal
from eva_tick_quote_flow_v3 import Trade, ValidatedTradeTape, parse_aggtrade_row

class V3Tests(unittest.TestCase):
    def test_signed_quote_notional(self):
        a=parse_aggtrade_row(["1","100","1","1","1","1760000000000","false"])
        b=parse_aggtrade_row(["2","200","1","2","2","1760000000001","true"])
        r=ValidatedTradeTape([a,b],symbol="BTCUSDT",venue="BINANCE_SPOT").signed_quote_flow(1760000000001000,1000)
        self.assertEqual(r["signed_quote_notional"],Decimal(-100))
        self.assertEqual(r["gross_quote_notional"],Decimal(300))
    def test_direct_constructor_validation(self):
        for args in [(1,100,Decimal(-1),Decimal(1),False),(1,100,Decimal(1),Decimal(0),False),(1,100,Decimal("NaN"),Decimal(1),False),(1,100,Decimal(1),Decimal(1),1)]:
            with self.assertRaises(ValueError): Trade(*args)
    def test_no_future_rows_in_feature(self):
        a=Trade(1,100,Decimal(100),Decimal(1),False)
        b=Trade(2,200,Decimal(200),Decimal(1),True)
        tape=ValidatedTradeTape([a,b],symbol="BTCUSDT",venue="BINANCE_SPOT")
        r=tape.signed_quote_flow(100,50)
        self.assertEqual(r["trade_count"],1)
        self.assertEqual(r["last_included_ts_us"],100)
    def test_future_bad_tape_rejected_at_ingest(self):
        a=Trade(1,100,Decimal(100),Decimal(1),False)
        b=Trade(2,90,Decimal(100),Decimal(1),False)
        with self.assertRaises(ValueError): ValidatedTradeTape([a,b],symbol="BTCUSDT",venue="BINANCE_SPOT")
    def test_same_timestamp_ids_strict(self):
        a=Trade(2,100,Decimal(100),Decimal(1),False)
        b=Trade(2,100,Decimal(100),Decimal(1),False)
        with self.assertRaises(ValueError): ValidatedTradeTape([a,b],symbol="BTCUSDT",venue="BINANCE_SPOT")
    def test_tape_is_immutable(self):
        tape=ValidatedTradeTape([],symbol="BTCUSDT",venue="BINANCE_SPOT")
        with self.assertRaises((AttributeError, TypeError)): tape.symbol="SOLUSDT"
    def test_symbol_and_venue_required(self):
        with self.assertRaises(ValueError): ValidatedTradeTape([],symbol="",venue="BINANCE_SPOT")
    def test_ms_us_normalization(self):
        ms=parse_aggtrade_row(["1","100","1","1","1","1760000000000","false"])
        us=parse_aggtrade_row(["2","100","1","2","2","1760000000001000","false"])
        self.assertEqual(us.ts_us-ms.ts_us,1000)

if __name__ == "__main__": unittest.main()
