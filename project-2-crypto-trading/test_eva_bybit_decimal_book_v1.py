import unittest
from decimal import Decimal

from eva_bybit_decimal_book_v1 import DecimalBookSnapshot


def event(*, symbol="BTCUSDT", depth=200, bids=None, asks=None):
    return {
        "topic": f"orderbook.{depth}.{symbol}",
        "type": "snapshot",
        "ts": 1735689600123,
        "cts": 1735689600122,
        "data": {
            "s": symbol, "u": 10, "seq": 100,
            "b": bids if bids is not None else [["100.000000000000000001", "2.5"], ["99.9", "1"]],
            "a": asks if asks is not None else [["100.000000000000000002", "1.5"], ["100.1", "2"]],
        },
    }


class DecimalBookSnapshotTests(unittest.TestCase):
    def test_exact_decimal_prices_and_features(self):
        book = DecimalBookSnapshot.from_bybit_event(event(), expected_symbol="BTCUSDT")
        self.assertEqual(book.bids[0].price, Decimal("100.000000000000000001"))
        self.assertEqual(book.asks[0].price, Decimal("100.000000000000000002"))
        features = book.features()
        self.assertEqual(features["bid_depth_base"], Decimal("3.5"))
        self.assertEqual(features["ask_depth_base"], Decimal("3.5"))
        self.assertGreater(features["spread_bps"], Decimal(0))

    def test_symbol_and_topic_are_bound(self):
        with self.assertRaises(ValueError):
            DecimalBookSnapshot.from_bybit_event(event(symbol="SOLUSDT"), expected_symbol="BTCUSDT")
        bad = event()
        bad["topic"] = "orderbook.50.BTCUSDT"
        with self.assertRaises(ValueError):
            DecimalBookSnapshot.from_bybit_event(bad, expected_symbol="BTCUSDT")

    def test_expected_symbol_requires_uppercase_ascii_alphanumeric_wire_text(self):
        for symbol in ("", " ", " BTCUSDT", "BTCUSDT ", "BTC USDT", "BTC/USDT", "BTC_USDT", "btcusdt", "ＢＴＣＵＳＤＴ"):
            with self.subTest(symbol=symbol), self.assertRaises(ValueError):
                DecimalBookSnapshot.from_bybit_event(event(), expected_symbol=symbol)

    def test_numeric_leading_symbol_is_accepted(self):
        book = DecimalBookSnapshot.from_bybit_event(
            event(symbol="1000PEPEUSDT"), expected_symbol="1000PEPEUSDT"
        )
        self.assertEqual(book.symbol, "1000PEPEUSDT")

    def test_delta_is_not_accepted_as_snapshot(self):
        bad = event()
        bad["type"] = "delta"
        with self.assertRaises(ValueError):
            DecimalBookSnapshot.from_bybit_event(bad, expected_symbol="BTCUSDT")

    def test_binary_float_input_is_rejected(self):
        with self.assertRaises(ValueError):
            DecimalBookSnapshot.from_bybit_event(
                event(bids=[[100.1, "2"]]), expected_symbol="BTCUSDT"
            )

    def test_non_finite_or_non_positive_values_are_rejected(self):
        for value in ("NaN", "Infinity", "0", "-1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                DecimalBookSnapshot.from_bybit_event(
                    event(bids=[[value, "2"]]), expected_symbol="BTCUSDT"
                )

    def test_non_decimal_wire_notation_is_rejected(self):
        for value in (" 100", "100 ", "+100", "1e2", "1_00", ".5", "1.", "１２"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                DecimalBookSnapshot.from_bybit_event(
                    event(bids=[[value, "2"]]), expected_symbol="BTCUSDT"
                )

    def test_duplicate_or_misordered_prices_are_rejected(self):
        for bids in (
            [["100", "1"], ["100", "2"]],
            [["99", "1"], ["100", "2"]],
        ):
            with self.subTest(bids=bids), self.assertRaises(ValueError):
                DecimalBookSnapshot.from_bybit_event(
                    event(bids=bids), expected_symbol="BTCUSDT"
                )

    def test_crossed_and_locked_books_are_rejected(self):
        for ask in ("100", "99"):
            with self.subTest(ask=ask), self.assertRaises(ValueError):
                DecimalBookSnapshot.from_bybit_event(
                    event(asks=[[ask, "1"]]), expected_symbol="BTCUSDT"
                )

    def test_bad_sequence_and_timestamp_types_are_rejected(self):
        bad = event()
        bad["data"]["seq"] = True
        with self.assertRaises(ValueError):
            DecimalBookSnapshot.from_bybit_event(bad, expected_symbol="BTCUSDT")
        bad = event()
        bad["cts"] = "1735689600122"
        with self.assertRaises(ValueError):
            DecimalBookSnapshot.from_bybit_event(bad, expected_symbol="BTCUSDT")

    def test_features_reject_invalid_level_count(self):
        book = DecimalBookSnapshot.from_bybit_event(event(), expected_symbol="BTCUSDT")
        for levels in (0, -1, True, 1.5):
            with self.subTest(levels=levels), self.assertRaises(ValueError):
                book.features(levels)


if __name__ == "__main__":
    unittest.main()
