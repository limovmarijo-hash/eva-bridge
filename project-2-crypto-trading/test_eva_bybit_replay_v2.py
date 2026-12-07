import unittest
from eva_bybit_book_replay_guard_v3 import BybitStandardBook, BookSyncError
from eva_bybit_replay_adapter_v2 import Book, asof_book, parse_bybit_trade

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

if __name__ == '__main__': unittest.main()
