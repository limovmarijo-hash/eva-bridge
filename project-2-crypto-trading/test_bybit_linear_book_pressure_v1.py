import unittest
from decimal import Decimal

from eva_bybit_decimal_book_v1 import DecimalBookSnapshot
from bybit_linear_book_pressure_v1 import compute_book_pressure


def event(*, bid_sizes=("3", "2", "2", "1", "1"), ask_sizes=("1", "1", "1", "1", "1")):
    bids = [[str(100 - index), size] for index, size in enumerate(bid_sizes)]
    asks = [[str(101 + index), size] for index, size in enumerate(ask_sizes)]
    return {
        "topic": "orderbook.200.BTCUSDT",
        "type": "snapshot",
        "ts": 1798329600000,
        "cts": 1798329600000,
        "data": {
            "s": "BTCUSDT", "u": 1, "seq": 1,
            "b": bids, "a": asks,
        },
    }


class BookPressureFeatureContractTests(unittest.TestCase):
    def parse(self, **kwargs):
        return DecimalBookSnapshot.from_bybit_event(
            event(**kwargs), expected_symbol="BTCUSDT", expected_depth=200
        )

    def test_positive_microprice_and_depth_pressure_are_long(self):
        result = compute_book_pressure(self.parse())
        self.assertEqual(result["levels_used"], 5)
        self.assertIsInstance(result["microprice_displacement_bps"], Decimal)
        self.assertIsInstance(result["depth_imbalance"], Decimal)
        self.assertEqual(result["mid"], Decimal("100.5"))
        self.assertEqual(result["microprice"], Decimal("100.75"))
        self.assertEqual(
            result["microprice_displacement_bps"],
            Decimal("24.875621890547263681592039800995024875621890547264"),
        )
        self.assertEqual(
            result["depth_imbalance"],
            Decimal("0.28571428571428571428571428571428571428571428571429"),
        )
        self.assertEqual(result["microprice_direction"], 1)
        self.assertEqual(result["depth_direction"], 1)

    def test_negative_microprice_and_depth_pressure_are_short(self):
        result = compute_book_pressure(
            self.parse(bid_sizes=("1",) * 5, ask_sizes=("3", "2", "2", "1", "1"))
        )
        self.assertEqual(result["microprice_direction"], -1)
        self.assertEqual(result["depth_direction"], -1)

    def test_microprice_and_depth_zero_are_neutral(self):
        result = compute_book_pressure(
            self.parse(bid_sizes=("1",) * 5, ask_sizes=("1",) * 5)
        )
        self.assertEqual(result["microprice_direction"], 0)
        self.assertEqual(result["depth_direction"], 0)
        self.assertEqual(result["microprice_displacement_bps"], Decimal(0))
        self.assertEqual(result["depth_imbalance"], Decimal(0))

    def test_fewer_than_five_levels_fails_closed(self):
        snapshot = self.parse(bid_sizes=("1",) * 4, ask_sizes=("1",) * 4)
        with self.assertRaisesRegex(ValueError, "five_valid_levels_required_on_both_sides"):
            compute_book_pressure(snapshot)

    def test_unvalidated_object_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "validated_decimal_book_snapshot_required"):
            compute_book_pressure({"bids": [], "asks": []})

    def test_no_float_feature_values_are_returned(self):
        result = compute_book_pressure(self.parse())
        for key in ("mid", "microprice", "microprice_displacement_bps", "depth_imbalance"):
            self.assertIsInstance(result[key], Decimal)
            self.assertTrue(result[key].is_finite())


if __name__ == "__main__":
    unittest.main()
