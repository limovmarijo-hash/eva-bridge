import unittest
from decimal import Decimal
from eva_tick_quote_flow_v2 import Trade, parse_aggtrade_row, signed_quote_flow

class QuoteFlowV2Tests(unittest.TestCase):
    def test_aggressor_sign_and_quote_notional(self):
        a = parse_aggtrade_row(["1","100","1","1","1","1760000000000","false"])
        b = parse_aggtrade_row(["2","200","1","2","2","1760000000001","true"])
        r = signed_quote_flow([a,b], 1760000000001000, 1000)
        self.assertEqual(r["signed_quote_notional"], Decimal(-100))
        self.assertEqual(r["gross_quote_notional"], Decimal(300))
        self.assertEqual(r["quote_imbalance"], Decimal(-100)/Decimal(300))

    def test_rejects_bad_aggressor_flag(self):
        with self.assertRaises(ValueError):
            parse_aggtrade_row(["1","100","1","1","1","1760000000000","yes"])

    def test_rejects_nonpositive_or_nonfinite_price_qty(self):
        for p,q in [("-1","1"),("0","1"),("NaN","1"),("1","0"),("1","Infinity")]:
            with self.subTest(p=p,q=q), self.assertRaises(ValueError):
                parse_aggtrade_row(["1",p,q,"1","1","1760000000000","false"])

    def test_rejects_out_of_order_or_duplicate_ids(self):
        a=Trade(2,200,Decimal(100),Decimal(1),False)
        b=Trade(1,100,Decimal(100),Decimal(1),False)
        with self.assertRaises(ValueError):
            signed_quote_flow([a,b],200,100)
        c=Trade(2,200,Decimal(100),Decimal(1),False)
        with self.assertRaises(ValueError):
            signed_quote_flow([a,c],200,100)

    def test_excludes_future_trade(self):
        a=Trade(1,100,Decimal(100),Decimal(1),False)
        b=Trade(2,200,Decimal(100),Decimal(1),False)
        r=signed_quote_flow([a,b],100,50)
        self.assertEqual(r["trade_count"],1)
        self.assertEqual(r["last_included_ts_us"],100)

    def test_millisecond_and_microsecond_timestamps(self):
        ms=parse_aggtrade_row(["1","100","1","1","1","1760000000000","false"])
        us=parse_aggtrade_row(["2","100","1","2","2","1760000000001000","false"])
        self.assertEqual(ms.ts_us,1760000000000000)
        self.assertEqual(us.ts_us,1760000000001000)

if __name__ == "__main__":
    unittest.main()
