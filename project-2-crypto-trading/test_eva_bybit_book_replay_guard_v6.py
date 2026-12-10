import unittest
from eva_bybit_book_replay_guard_v6 import BybitStandardBook, BookSyncError

def ev(kind, u, seq, ts, cts, b=None, a=None):
    return {"type":kind,"ts":ts,"cts":cts,
            "data":{"u":u,"seq":seq,"b":b or [],"a":a or []}}

class GuardV6DuplicateDeltaTests(unittest.TestCase):
    def make_book(self):
        x=BybitStandardBook()
        x.apply(ev("snapshot",10,100,1000,999,
                   [[100,2],[99,3]], [[101,4],[102,5]]))
        return x

    def test_duplicate_bid_price_rejected_and_quarantined(self):
        x=self.make_book()
        with self.assertRaises(BookSyncError):
            x.apply(ev("delta",11,101,1001,1000,
                      [[100,3],[100,4]], []))
        with self.assertRaises(BookSyncError):
            x.state()

    def test_duplicate_ask_price_rejected_and_quarantined(self):
        x=self.make_book()
        with self.assertRaises(BookSyncError):
            x.apply(ev("delta",11,101,1001,1000,
                      [], [[101,3],[101,4]]))
        with self.assertRaises(BookSyncError):
            x.state()

    def test_distinct_delta_levels_apply(self):
        x=self.make_book()
        s=x.apply(ev("delta",11,101,1001,1000,
                     [[100,3],[98,1]], [[101,2],[103,1]]))
        self.assertEqual(dict(s.bids)[100.0],3.0)
        self.assertEqual(dict(s.bids)[98.0],1.0)
        self.assertEqual(dict(s.asks)[101.0],2.0)
        self.assertEqual(dict(s.asks)[103.0],1.0)

    def test_duplicate_then_fresh_snapshot_recovers(self):
        x=self.make_book()
        with self.assertRaises(BookSyncError):
            x.apply(ev("delta",11,101,1001,1000,
                       [[100,3],[100,4]], []))
        s=x.apply(ev("snapshot",1,110,1002,1001,
                     [[100.5,2]], [[101.5,2]]))
        self.assertTrue(x.synced)
        self.assertEqual(s.bids[0][0],100.5)

if __name__ == "__main__":
    unittest.main()
