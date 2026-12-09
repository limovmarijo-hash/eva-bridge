import unittest
from eva_bybit_book_replay_guard_v5 import BybitStandardBook, BookSyncError

def ev(kind,u,seq,ts,cts,b=None,a=None):
    return {"type":kind,"ts":ts,"cts":cts,"data":{"u":u,"seq":seq,"b":b or [],"a":a or []}}

class GuardV5Tests(unittest.TestCase):
    def book(self):
        x=BybitStandardBook()
        x.apply(ev("snapshot",10,100,1000,999,[[100,2],[99,3]],[[101,4],[102,5]]))
        return x
    def test_valid_standard_u_gap_allowed(self):
        x=self.book()
        self.assertEqual(x.apply(ev("delta",15,105,1001,1000,[[100,3]],[])).update_id,15)
    def test_zero_size_deletes(self):
        x=self.book()
        s=x.apply(ev("delta",11,101,1001,1000,[[99,0]],[]))
        self.assertNotIn(99,dict(s.bids))
    def test_invalid_delta_quarantines_even_without_mutation(self):
        x=self.book()
        with self.assertRaises(BookSyncError):
            x.apply(ev("delta",11,101,1001,1000,[["nan",2]],[]))
        with self.assertRaises(BookSyncError):
            x.state()
    def test_invalid_snapshot_quarantines_old_state(self):
        x=self.book()
        with self.assertRaises(BookSyncError):
            x.apply(ev("snapshot",20,110,1002,1001,[["nan",2]],[[101,2]]))
        with self.assertRaises(BookSyncError):
            x.state()
    def test_fresh_snapshot_recovers(self):
        x=self.book()
        with self.assertRaises(BookSyncError):
            x.apply(ev("delta",11,101,1001,1000,[["nan",2]],[]))
        s=x.apply(ev("snapshot",1,110,1002,1001,[[100.5,2]],[[101.5,2]]))
        self.assertEqual(s.bids[0][0],100.5)
    def test_duplicate_snapshot_level_rejected(self):
        x=BybitStandardBook()
        with self.assertRaises(BookSyncError):
            x.apply(ev("snapshot",1,1,1000,999,[[100,1],[100,2]],[[101,1]]))
    def test_nonfinite_and_nonpositive_delta_rejected(self):
        x=self.book()
        for bad in ["inf", "nan", -1]:
            with self.assertRaises(BookSyncError):
                x.apply(ev("delta",11,101,1001,1000,[[100,bad]],[]))
            x.apply(ev("snapshot",1,102,1002,1001,[[100,2]],[[101,2]]))
    def test_crossed_book_quarantines(self):
        x=self.book()
        with self.assertRaises(BookSyncError):
            x.apply(ev("delta",11,101,1001,1000,[],[[100,1]]))
        with self.assertRaises(BookSyncError):
            x.state()
    def test_timestamp_regression_quarantines(self):
        x=self.book()
        with self.assertRaises(BookSyncError):
            x.apply(ev("delta",11,101,999,998,[[100,3]],[]))
        with self.assertRaises(BookSyncError):
            x.state()
    def test_u1_snapshot_resets(self):
        x=self.book()
        s=x.apply(ev("snapshot",1,110,1002,1001,[[100.5,2]],[[101.5,2]]))
        self.assertEqual(s.update_id,1)
    def test_boolean_metadata_rejected(self):
        x=self.book()
        e=ev("delta",11,101,1001,1000,[[100,3]],[])
        e["data"]["u"]=True
        with self.assertRaises(BookSyncError):
            x.apply(e)
        with self.assertRaises(BookSyncError):
            x.state()

if __name__ == "__main__": unittest.main()
