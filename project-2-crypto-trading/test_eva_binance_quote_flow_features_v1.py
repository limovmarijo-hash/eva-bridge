import unittest
from eva_binance_quote_flow_features_v1 import Trade, parse_aggtrade_row, signed_quote_flow

class QuoteFlowTests(unittest.TestCase):
    def test_buyer_maker_sign(self):
        seller = parse_aggtrade_row(["1","100","2","1","1","1760000000000","true"])
        buyer = parse_aggtrade_row(["2","100","1","2","2","1760000000001","false"])
        self.assertEqual(seller.signed_quote_notional, -200)
        self.assertEqual(buyer.signed_quote_notional, 100)
    def test_quote_notional_not_base_quantity(self):
        trades = [Trade(1,100,100,100,False), Trade(2,101,101,100,True)]
        result = signed_quote_flow(trades,101,100)
        self.assertAlmostEqual(result["quote_imbalance"], (10000-10100)/(10000+10100))
    def test_malformed_aggressor_flag_rejected(self):
        with self.assertRaises(ValueError):
            parse_aggtrade_row(["1","100","1","1","1","1760000000000","yes"])
    def test_non_finite_price_rejected(self):
        with self.assertRaises(ValueError):
            parse_aggtrade_row(["1","nan","1","1","1","1760000000000","false"])
    def test_out_of_order_rows_rejected(self):
        trades = [Trade(2,101,100,1,False), Trade(1,100,100,1,False)]
        with self.assertRaises(ValueError):
            signed_quote_flow(trades,101,100)
    def test_future_event_excluded(self):
        trades = [Trade(1,100,100,1,False), Trade(2,200,100,1,False)]
        self.assertEqual(signed_quote_flow(trades,100,50)["trade_count"],1)

if __name__ == "__main__":
    unittest.main()
