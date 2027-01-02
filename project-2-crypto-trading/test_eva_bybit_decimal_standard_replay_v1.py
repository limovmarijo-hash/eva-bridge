import unittest
from decimal import Decimal

from eva_bybit_decimal_standard_replay_v1 import (
    DecimalBookReplayError,
    DecimalStandardBook,
)


def event(kind, u, seq, ts, bids, asks, *, symbol="BTCUSDT", depth=200):
    return {
        "topic": f"orderbook.{depth}.{symbol}",
        "type": kind,
        "ts": ts,
        "cts": ts,
        "data": {"s": symbol, "u": u, "seq": seq, "b": bids, "a": asks},
    }


def snapshot(u=10, seq=100, ts=1000):
    return event(
        "snapshot", u, seq, ts,
        [["100", "2"], ["99", "3"]],
        [["101", "4"], ["102", "5"]],
    )


class DecimalStandardBookReplayTests(unittest.TestCase):
    def setUp(self):
        self.book = DecimalStandardBook(expected_symbol="BTCUSDT", depth=200, max_levels=2)

    def test_snapshot_and_delta_updates_inserts_and_deletes_exactly(self):
        initial = self.book.apply(snapshot())
        self.assertEqual(initial.bids[0].price, Decimal("100"))
        self.assertEqual(initial.asks[0].price, Decimal("101"))

        updated = self.book.apply(event(
            "delta", 14, 105, 1001,
            [["100", "1"], ["99", "0"], ["98", "7"]],
            [["101", "0"], ["103", "8"]],
        ))
        self.assertEqual([(x.price, x.size) for x in updated.bids],
                         [(Decimal("100"), Decimal("1")), (Decimal("98"), Decimal("7"))])
        self.assertEqual([(x.price, x.size) for x in updated.asks],
                         [(Decimal("102"), Decimal("5")), (Decimal("103"), Decimal("8"))])
        self.assertEqual(updated.update_id, 14)

    def test_standard_channel_accepts_update_and_cross_sequence_jumps(self):
        self.book.apply(snapshot())
        state = self.book.apply(event("delta", 20, 9000, 1001, [], []))
        self.assertEqual(state.update_id, 20)
        self.assertEqual(state.sequence, 9000)

    def test_delta_before_snapshot_is_rejected(self):
        with self.assertRaisesRegex(DecimalBookReplayError, "delta before valid snapshot"):
            self.book.apply(event("delta", 11, 101, 1001, [], []))

    def test_stale_update_id_invalidates_state_until_new_snapshot(self):
        self.book.apply(snapshot())
        with self.assertRaisesRegex(DecimalBookReplayError, "stale or duplicate update ID"):
            self.book.apply(event("delta", 10, 101, 1001, [], []))
        with self.assertRaisesRegex(DecimalBookReplayError, "book is not synchronized"):
            self.book.state()

    def test_cross_sequence_regression_invalidates_state(self):
        self.book.apply(snapshot())
        with self.assertRaisesRegex(DecimalBookReplayError, "cross-sequence regressed"):
            self.book.apply(event("delta", 11, 99, 1001, [], []))
        with self.assertRaisesRegex(DecimalBookReplayError, "book is not synchronized"):
            self.book.state()

    def test_timestamp_regression_invalidates_state(self):
        self.book.apply(snapshot())
        with self.assertRaisesRegex(DecimalBookReplayError, "timestamp regressed"):
            self.book.apply(event("delta", 11, 101, 999, [], []))
        with self.assertRaisesRegex(DecimalBookReplayError, "book is not synchronized"):
            self.book.state()

    def test_new_snapshot_replaces_prior_book(self):
        self.book.apply(snapshot())
        replacement = event(
            "snapshot", 1, 200, 2000,
            [["90", "6"]], [["91", "7"]],
        )
        state = self.book.apply(replacement)
        self.assertEqual([(x.price, x.size) for x in state.bids],
                         [(Decimal("90"), Decimal("6"))])
        self.assertEqual([(x.price, x.size) for x in state.asks],
                         [(Decimal("91"), Decimal("7"))])

    def test_crossed_delta_is_rejected_and_invalidates_state(self):
        self.book.apply(snapshot())
        with self.assertRaisesRegex(DecimalBookReplayError, "crossed or locked"):
            self.book.apply(event("delta", 11, 101, 1001, [["101", "1"]], []))
        with self.assertRaisesRegex(DecimalBookReplayError, "book is not synchronized"):
            self.book.state()

    def test_duplicate_prices_and_non_plain_decimal_values_are_rejected(self):
        duplicate = event(
            "delta", 11, 101, 1001,
            [["100", "1"], ["100", "2"]], [],
        )
        self.book.apply(snapshot())
        with self.assertRaisesRegex(DecimalBookReplayError, "duplicate price"):
            self.book.apply(duplicate)
        self.book.apply(snapshot())
        malformed = event("delta", 11, 101, 1001, [["1e2", "1"]], [])
        with self.assertRaisesRegex(DecimalBookReplayError, "plain decimal strings"):
            self.book.apply(malformed)

    def test_malformed_replacement_snapshot_invalidates_prior_state(self):
        self.book.apply(snapshot())
        crossed = event(
            "snapshot", 1, 200, 2000,
            [["101", "1"]], [["101", "2"]],
        )
        with self.assertRaisesRegex(DecimalBookReplayError, "crossed or locked"):
            self.book.apply(crossed)
        with self.assertRaisesRegex(DecimalBookReplayError, "book is not synchronized"):
            self.book.state()

    def test_wrong_identity_is_rejected(self):
        with self.assertRaisesRegex(DecimalBookReplayError, "mismatched order-book topic"):
            self.book.apply(event("snapshot", 10, 100, 1000, [["100", "1"]], [["101", "1"]], symbol="SOLUSDT"))


if __name__ == "__main__":
    unittest.main()
