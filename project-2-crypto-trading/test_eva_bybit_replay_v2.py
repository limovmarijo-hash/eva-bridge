import unittest
from decimal import Decimal
from eva_bybit_book_replay_guard_v3 import BybitStandardBook, BookSyncError
from eva_bybit_replay_adapter_v2 import Book, asof_book, parse_bybit_trade, parse_bybit_archive_trade

def ev(kind,u,seq,ts,cts,b=None,a=None):
    return {'type':kind,'ts':ts,'cts':cts,'data':{'u':u,'seq':seq,'b':b or [],'a':a or []}}

class StrictReplayTests(unittest.TestCase):
    def test_timestamp_regression_quarantines(self):
        x=BybitStandardBook(); x.apply(ev('snapshot',100,500,2000,1999,[[100,2]],[[101,3]]))
        with self.assertRaises(BookSyncError): x.apply(ev('delta',101,501,1500,1499,[[100,4]],[]))
        with self.assertRaises(BookSyncError): x.state()
    def test_nan_book_price_rejected(self):
        with self.assertRaises(ValueError): Book.from_bybit_snapshot({'cts':1000,'seq':1,'b':[['nan','1']],'a':[['101','1']]})
    def test_infinite_book_size_rejected(self):
        with self.assertRaises(ValueError): Book.from_bybit_snapshot({'cts':1000,'seq':1,'b':[['100','inf']],'a':[['101','1']]})
    def test_duplicate_prices_rejected(self):
        with self.assertRaises(ValueError): Book.from_bybit_snapshot({'cts':1000,'seq':1,'b':[['100','1'],['100','2']],'a':[['101','1']]})
    def test_asof_tie_breaks_by_matching_engine_seq(self):
        b1=Book(1000,((100.,1.),),((102.,1.),),10)
        b2=Book(1000,((101.,1.),),((103.,1.),),11)
        self.assertEqual(asof_book([b1,b2],1000,0).seq,11)
    def test_future_book_never_selected(self):
        b=Book(1001,((100.,1.),),((101.,1.),),2)
        self.assertIsNone(asof_book([b],1000,10))
    def test_nonfinite_trade_rejected(self):
        with self.assertRaises(ValueError): parse_bybit_trade({'side':'Buy','time':'1','price':'nan','size':'1'})


    def test_archive_trade_preserves_submillisecond_timestamp_and_decimal_notional(self):
        trade = parse_bybit_archive_trade({
            "timestamp": "1700000000.1234", "symbol": "BTCUSDT",
            "side": "Buy", "size": "0.0125", "price": "42000.10",
            "trdMatchID": "archive-trade-1",
        }, expected_symbol="BTCUSDT")
        self.assertEqual(trade.ts_us, 1700000000123400)
        self.assertEqual(trade.signed_quote_notional, Decimal("525.001250"))

    def test_archive_trade_sell_has_negative_signed_notional(self):
        trade = parse_bybit_archive_trade({
            "timestamp": "1700000000.0001", "symbol": "SOLUSDT",
            "side": "Sell", "size": "2.5", "price": "100.20",
            "trdMatchID": "archive-trade-2",
        })
        self.assertEqual(trade.signed_quote_notional, Decimal("-250.500"))

    def test_archive_trade_rejects_wrong_symbol(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            parse_bybit_archive_trade({
                "timestamp": "1700000000.0001", "symbol": "SOLUSDT",
                "side": "Buy", "size": "1", "price": "100",
                "trdMatchID": "archive-trade-3",
            }, expected_symbol="BTCUSDT")

    def test_archive_trade_rejects_submicrosecond_timestamp(self):
        with self.assertRaisesRegex(ValueError, "microsecond precision"):
            parse_bybit_archive_trade({
                "timestamp": "1700000000.0000001", "symbol": "BTCUSDT",
                "side": "Buy", "size": "1", "price": "100",
                "trdMatchID": "archive-trade-4",
            })

    def test_archive_trade_rejects_nonfinite_values_and_missing_id(self):
        base = {
            "timestamp": "1700000000.0001", "symbol": "BTCUSDT",
            "side": "Buy", "size": "1", "price": "100",
            "trdMatchID": "archive-trade-5",
        }
        with self.assertRaisesRegex(ValueError, "price or size"):
            parse_bybit_archive_trade(dict(base, price="NaN"))
        with self.assertRaisesRegex(ValueError, "missing trdMatchID"):
            parse_bybit_archive_trade(dict(base, trdMatchID=""))

if __name__ == '__main__': unittest.main()
