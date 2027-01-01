"""Synthetic tests for the pre-registered Bybit top-of-book QI statistics."""
import unittest

from bybit_btc_queue_imbalance import (
    forward_mid_return_bps,
    queue_imbalance,
    summarize_queue_imbalance_samples,
)


class QueueImbalanceStatisticsTests(unittest.TestCase):
    def test_queue_imbalance_uses_top_level_displayed_sizes(self):
        self.assertAlmostEqual(queue_imbalance("3", "1"), 0.5)
        self.assertAlmostEqual(queue_imbalance("1", "3"), -0.5)
        self.assertEqual(queue_imbalance("2.5", "2.5"), 0.0)

    def test_rejects_nonpositive_or_nonfinite_top_sizes(self):
        for bid, ask in (("0", "1"), ("1", "0"), ("-1", "2"), ("NaN", "1"), ("Infinity", "1")):
            with self.subTest(bid=bid, ask=ask):
                with self.assertRaises(ValueError):
                    queue_imbalance(bid, ask)

    def test_forward_mid_return_is_signed_and_in_basis_points(self):
        self.assertAlmostEqual(forward_mid_return_bps("100", "101"), 100.0)
        self.assertAlmostEqual(forward_mid_return_bps("100", "99"), -100.0)
        self.assertEqual(forward_mid_return_bps("100", "100"), 0.0)

    def test_insufficient_groups_do_not_publish_a_signal_or_bootstrap(self):
        rows = [
            {"block_10m": "b0", "qi": 0.7, "return_1s_bps": 1, "return_5s_bps": 2, "return_30s_bps": 3},
            {"block_10m": "b0", "qi": -0.7, "return_1s_bps": -1, "return_5s_bps": -2, "return_30s_bps": -3},
        ]
        report = summarize_queue_imbalance_samples(
            rows, min_total_samples=3, min_group_samples=1, bootstrap_replicates=10,
        )
        self.assertEqual(report["status"], "INSUFFICIENT_SAMPLE")
        self.assertFalse(report["sample_gates"]["passed"])
        self.assertEqual(report["horizons"], {})

    def test_block_bootstrap_is_deterministic_and_reports_all_horizons(self):
        rows = []
        for block_index in range(8):
            block = f"2026-12-24T00:{block_index * 10:02d}Z"
            for index in range(4):
                rows.append({
                    "block_10m": block,
                    "qi": 0.7,
                    "return_1s_bps": 1.0 + block_index / 10,
                    "return_5s_bps": 1.5 + block_index / 10,
                    "return_30s_bps": 2.0 + block_index / 10,
                })
                rows.append({
                    "block_10m": block,
                    "qi": -0.7,
                    "return_1s_bps": -1.0 - block_index / 10,
                    "return_5s_bps": -1.5 - block_index / 10,
                    "return_30s_bps": -2.0 - block_index / 10,
                })
        kwargs = dict(
            min_total_samples=10, min_group_samples=5,
            bootstrap_replicates=200, random_seed=20270101,
        )
        first = summarize_queue_imbalance_samples(rows, **kwargs)
        second = summarize_queue_imbalance_samples(rows, **kwargs)
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "PRIMARY_CRITERION_MET")
        self.assertEqual(set(first["horizons"]), {"1s", "5s", "30s"})
        self.assertGreater(first["horizons"]["1s"]["high_minus_low_bps"], 0.5)
        self.assertGreater(first["horizons"]["1s"]["block_bootstrap_95pct_ci"][0], 0)

    def test_incomplete_paired_block_bootstrap_fails_closed(self):
        rows = []
        for block_index in range(10):
            qi = 0.7 if block_index == 0 else -0.7 if block_index == 1 else 0.0
            rows.append({
                "block_10m": f"block-{block_index}",
                "qi": qi,
                "return_1s_bps": 1.0 if qi >= 0.5 else -1.0,
                "return_5s_bps": 2.0 if qi >= 0.5 else -2.0,
                "return_30s_bps": 3.0 if qi >= 0.5 else -3.0,
            })

        report = summarize_queue_imbalance_samples(
            rows, min_total_samples=10, min_group_samples=1,
            bootstrap_replicates=1000, random_seed=20270101,
        )
        self.assertTrue(report["sample_gates"]["passed"])
        self.assertEqual(report["status"], "BOOTSTRAP_INCOMPLETE")
        self.assertFalse(report["primary_signal_criterion"]["supported"])
        for horizon in ("1s", "5s", "30s"):
            self.assertLess(
                report["horizons"][horizon]["bootstrap_replicates_completed"],
                report["bootstrap_replicates_requested"],
            )

    def test_block_bootstrap_pairs_the_same_draws_across_horizons(self):
        rows = []
        for block_index in range(8):
            high_return = 1.0 + block_index / 10
            low_return = -1.0 - block_index / 10
            rows.extend((
                {
                    "block_10m": f"block-{block_index}",
                    "qi": 0.7,
                    "return_1s_bps": high_return,
                    "return_5s_bps": 2 * high_return,
                    "return_30s_bps": 3 * high_return,
                },
                {
                    "block_10m": f"block-{block_index}",
                    "qi": -0.7,
                    "return_1s_bps": low_return,
                    "return_5s_bps": 2 * low_return,
                    "return_30s_bps": 3 * low_return,
                },
            ))

        report = summarize_queue_imbalance_samples(
            rows, min_total_samples=10, min_group_samples=5,
            bootstrap_replicates=500, random_seed=20270101,
        )
        self.assertEqual(report["status"], "PRIMARY_CRITERION_MET")
        ci_1s = report["horizons"]["1s"]["block_bootstrap_95pct_ci"]
        ci_5s = report["horizons"]["5s"]["block_bootstrap_95pct_ci"]
        ci_30s = report["horizons"]["30s"]["block_bootstrap_95pct_ci"]
        for lower, upper in zip(ci_1s, ci_5s):
            self.assertAlmostEqual(upper, 2 * lower, places=12)
        for lower, upper in zip(ci_1s, ci_30s):
            self.assertAlmostEqual(upper, 3 * lower, places=12)

    def test_rejects_boolean_and_nonfinite_sample_values(self):
        base = {"block_10m": "b0", "qi": 0.7, "return_1s_bps": 1, "return_5s_bps": 2, "return_30s_bps": 3}
        for field, value in (("qi", True), ("return_1s_bps", float("nan")), ("return_5s_bps", float("inf"))):
            with self.subTest(field=field):
                row = dict(base)
                row[field] = value
                with self.assertRaises(ValueError):
                    summarize_queue_imbalance_samples(
                        [row], min_total_samples=1, min_group_samples=1, bootstrap_replicates=1,
                    )


if __name__ == "__main__":
    unittest.main()
