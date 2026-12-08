import unittest
from eva_bybit_book_replay_guard_v4 import BybitStandardBook, BookSyncError

def ev(kind,u,seq,ts,cts,b=None,a=None):
    return {'type':kind,'ts':ts,'cts':cts,'data':{'u':u,'seq':seq,'b':b or [],'a':a or []}}

class GuardV4Tests(unittest.TestCase):
    def book(self):
        x=BybitStandardBook(); x.apply(ev('snapshot',10,100,1000,999,[[100,2],[99,3]],[[101,4],[102,5]])); return x
    def test_valid_nonconsecutive_standard_u(self):
        x=self.book(); self.assertEqual(x.apply(ev('delta',15,105,1001,1000,[[100,3]],[])).update_id,15)
    def test_zero_size_deletes(self):
        x=self.book(); s=x.apply(ev('delta',11,101,1001,1000,[[99,0]],[])); self.assertNotIn(99,dict(s.bids))
    def test_nan_snapshot_rejected(self):
        with self.assertRaises(BookSyncError): BybitStandardBook().apply(ev('snapshot',1,1,1000,999,[['nan',1]],[[101,1]]))
    def test_inf_snapshot_rejected(self):
        with self.assertRaises(BookSyncError): BybitStandardBook().apply(ev('snapshot',1,1,1000,999,[[100,'inf']],[[101,1]]))
    def test_duplicate_snapshot_level_rejected(self):
        with self.assertRaises(BookSyncError): BybitStandardBook().apply(ev('snapshot',1,1,1000,999,[[100,1],[100,2]],[[101,1]]))
    def test_unsorted_snapshot_rejected(self):
        with self.assertRaises(BookSyncError): BybitStandardBook().apply(ev('snapshot',1,1,1000,999,[[99,1],[100,2]],[[101,1]]))
    def test_nan_delta_does_not_mutate_book(self):
        x=self.book(); before=x.state()
        with self.assertRaises(BookSyncError): x.apply(ev('delta',11,101,1001,1000,[['nan',2]],[]))
        self.assertEqual(x.state(),before)
    def test_timestamp_regression_quarantines(self):
        x=self.book()
        with self.assertRaises(BookSyncError): x.apply(ev('delta',11,101,999,998,[[100,3]],[]))
        with self.assertRaises(BookSyncError): x.state()
    def test_u1_snapshot_resets_book(self):
        x=self.book(); s=x.apply(ev('snapshot',1,110,1002,1001,[[100.5,2]],[[101.5,2]])); self.assertEqual(s.update_id,1); self.assertEqual(s.bids[0][0],100.5)
    def test_crossed_book_quarantines(self):
        x=self.book()
        with self.assertRaises(BookSyncError): x.apply(ev('delta',11,101,1001,1000,[],[[100,1]]))
        with self.assertRaises(BookSyncError): x.state()

if __name__ == '__main__': unittest.main()
