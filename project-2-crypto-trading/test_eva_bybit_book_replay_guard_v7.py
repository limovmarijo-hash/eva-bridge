import unittest
from eva_bybit_book_replay_guard_v7 import BybitIdentityBoundBook, BookSyncError

def event(kind="snapshot", symbol="BTCUSDT", depth=50, u=10, seq=100):
    return {"topic":f"orderbook.{depth}.{symbol}","type":kind,"ts":1000+u,
            "cts":999+u,"data":{"s":symbol,"u":u,"seq":seq,
            "b":[["100","2"]],"a":[["101","3"]]}}

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.book=BybitIdentityBoundBook("BTCUSDT",50,50)

    def test_correct_snapshot(self):
        self.assertEqual(self.book.apply(event()).bids[0][0],100.0)

    def test_cross_symbol_snapshot_rejected(self):
        with self.assertRaises(BookSyncError): self.book.apply(event(symbol="SOLUSDT"))
        self.assertFalse(self.book.synced)

    def test_cross_symbol_delta_rejected_and_quarantined(self):
        self.book.apply(event())
        bad=event("delta",symbol="SOLUSDT",u=11,seq=101)
        with self.assertRaises(BookSyncError): self.book.apply(bad)
        self.assertFalse(self.book.synced)

    def test_wrong_depth_topic_rejected(self):
        bad=event(); bad["topic"]="orderbook.200.BTCUSDT"
        with self.assertRaises(BookSyncError): self.book.apply(bad)

    def test_missing_topic_rejected(self):
        bad=event(); del bad["topic"]
        with self.assertRaises(BookSyncError): self.book.apply(bad)

    def test_missing_symbol_rejected(self):
        bad=event(); del bad["data"]["s"]
        with self.assertRaises(BookSyncError): self.book.apply(bad)

    def test_valid_snapshot_recovers_after_identity_failure(self):
        bad=event(symbol="SOLUSDT")
        with self.assertRaises(BookSyncError): self.book.apply(bad)
        state=self.book.apply(event(u=12,seq=102))
        self.assertTrue(self.book.synced)
        self.assertEqual(state.update_id,12)

if __name__ == "__main__": unittest.main()
