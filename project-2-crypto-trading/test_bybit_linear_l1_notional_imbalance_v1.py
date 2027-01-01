import datetime as dt
import unittest
from decimal import Decimal

from bybit_linear_l1_notional_imbalance_v1 import compute_imbalance_markouts


def day_start():
    return int(dt.datetime(2026, 12, 26, tzinfo=dt.timezone.utc).timestamp() * 1000)


def quote_fixture(*, bid_size=2, ask_size=1, bid=100, ask=101):
    start = day_start()
    cts = [start + 59_999, start + 60_100, start + 61_000, start + 65_100, start + 90_100]
    bids = [bid, bid, bid + 0.5, bid + 0.5, bid + 1]
    asks = [ask, ask, ask + 0.5, ask + 0.5, ask + 1]
    bid_sizes = [bid_size] * len(cts)
    ask_sizes = [ask_size] * len(cts)
    return cts, bids, asks, bid_sizes, ask_sizes


class L1NotionalImbalanceTests(unittest.TestCase):
    def compute(self, arrays):
        return compute_imbalance_markouts(
            "2026-12-26", "BTCUSDT", *arrays,
            latency_scenarios_ms=(100,),
            max_quote_age_ms=250,
            notional_usdt=Decimal("100"),
        )

    def test_positive_notional_imbalance_produces_long_signal(self):
        report = self.compute(quote_fixture())
        scenario = report["latency_scenarios"]["100ms"]
        self.assertEqual(scenario["eligible_decisions"], 1)
        self.assertGreater(scenario["feature_imbalance_mean"], 0)
        self.assertEqual(scenario["horizons"]["1000ms"]["signal"]["samples"], 1)
        self.assertEqual(scenario["horizons"]["5000ms"]["signal"]["samples"], 1)
        self.assertEqual(scenario["horizons"]["30000ms"]["signal"]["samples"], 1)

    def test_negative_notional_imbalance_produces_short_signal(self):
        arrays = quote_fixture(bid_size=1, ask_size=2)
        report = self.compute(arrays)
        scenario = report["latency_scenarios"]["100ms"]
        self.assertEqual(scenario["eligible_decisions"], 1)
        self.assertLess(scenario["feature_imbalance_mean"], 0)
        self.assertEqual(scenario["horizons"]["1000ms"]["signal"]["samples"], 1)

    def test_zero_imbalance_is_excluded(self):
        arrays = quote_fixture(bid=100, ask=200, bid_size=2, ask_size=1)
        report = self.compute(arrays)
        scenario = report["latency_scenarios"]["100ms"]
        self.assertEqual(scenario["zero_imbalance_decisions"], 1)
        self.assertEqual(scenario["eligible_decisions"], 0)
        self.assertEqual(scenario["horizons"]["1000ms"]["signal"]["samples"], 0)

    def test_quote_after_decision_is_not_used(self):
        start = day_start()
        arrays = ([start + 60_001], [100], [101], [2], [2])
        report = self.compute(arrays)
        scenario = report["latency_scenarios"]["100ms"]
        self.assertEqual(scenario["eligible_decisions"], 0)
        self.assertEqual(scenario["decision_quote_rejected"], 1440)

    def test_misaligned_quote_arrays_fail_closed(self):
        arrays = quote_fixture()
        arrays[2].pop()
        with self.assertRaisesRegex(ValueError, "book_quote_arrays_misaligned"):
            self.compute(arrays)

    def test_nonmonotonic_cts_fails_closed(self):
        arrays = list(quote_fixture())
        arrays[0] = list(arrays[0])
        arrays[0][2], arrays[0][3] = arrays[0][3], arrays[0][2]
        with self.assertRaisesRegex(ValueError, "book_cts_not_monotonic"):
            self.compute(arrays)

    def test_candidate_holdout_is_not_allowed(self):
        arrays = quote_fixture()
        with self.assertRaisesRegex(ValueError, "training_date_must_be_allowlisted_iso_utc_date"):
            compute_imbalance_markouts("2026-12-30", "BTCUSDT", *arrays)


    def test_first_utc_minute_boundary_is_included(self):
        start = day_start()
        arrays = (
            [start, start + 100, start + 1_000, start + 5_100, start + 30_100],
            [100, 100, 100.5, 100.5, 101],
            [101, 101, 101.5, 101.5, 102],
            [2, 2, 2, 2, 2],
            [1, 1, 1, 1, 1],
        )
        report = self.compute(arrays)
        scenario = report["latency_scenarios"]["100ms"]
        self.assertEqual(scenario["eligible_decisions"], 1)
        self.assertEqual(scenario["horizons"]["1000ms"]["signal"]["samples"], 1)

    def test_next_day_midnight_is_not_a_decision_boundary(self):
        start = day_start()
        day_end = start + 86_400_000
        arrays = ([day_end], [100], [101], [2], [2])
        report = self.compute(arrays)
        scenario = report["latency_scenarios"]["100ms"]
        self.assertEqual(scenario["decision_quote_rejected"], 1440)
        self.assertEqual(scenario["entry_target_outside_utc_day"], 0)


if __name__ == "__main__":
    unittest.main()
