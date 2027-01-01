import csv
import gzip
import io
import json
import tempfile
import unittest
from array import array
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from bybit_btc_daily_archive_audit import audit_orderbook_lines
from bybit_linear_executable_markout_v1 import (
    aggregate_minute_flows,
    compute_markouts,
    deterministic_random_direction,
    executable_markout_bp,
    quote_supports_notional,
    select_quote,
    validate_training_date,
)


class BybitLinearExecutableMarkoutTests(unittest.TestCase):
    def test_audit_collects_only_validated_top_of_book_states(self):
        messages = [
            {
                "topic": "orderbook.200.BTCUSDT", "type": "snapshot",
                "ts": 1000, "cts": 1000,
                "data": {
                    "s": "BTCUSDT", "u": 1, "seq": 1,
                    "b": [["100", "2"], ["99", "3"]],
                    "a": [["101", "2"], ["102", "3"]],
                },
            },
            {
                "topic": "orderbook.200.BTCUSDT", "type": "delta",
                "ts": 1100, "cts": 1100,
                "data": {
                    "s": "BTCUSDT", "u": 2, "seq": 2,
                    "b": [["100.5", "1.5"]], "a": [],
                },
            },
        ]
        lines = io.StringIO("".join(json.dumps(item) + "\n" for item in messages))
        report = audit_orderbook_lines(
            lines, "BTCUSDT", collect_clocks=True, collect_quotes=True
        )
        self.assertEqual(report["book_replay_applied"], 2)
        self.assertEqual(report["book_replay_errors"], 0)
        self.assertTrue(report["book_replay_synced"])
        self.assertEqual(list(report["_clock_cts_values"]), [1000, 1100])
        self.assertEqual(list(report["_best_bid_values"]), [100.0, 100.5])
        self.assertEqual(list(report["_best_ask_values"]), [101.0, 101.0])
        self.assertEqual(list(report["_best_bid_size_values"]), [2.0, 1.5])
        self.assertEqual(list(report["_best_ask_size_values"]), [2.0, 2.0])

    def test_select_quote_uses_latest_state_at_or_before_target(self):
        cts = array("Q", [1000, 1100, 1100, 1200])
        bid = array("d", [99, 100, 100.5, 101])
        ask = array("d", [101, 102, 102.5, 103])
        bid_size = array("d", [2, 2, 2, 2])
        ask_size = array("d", [2, 2, 2, 2])
        quote = select_quote(cts, bid, ask, bid_size, ask_size, 1150, 100)
        self.assertEqual(quote["cts_ms"], 1100)
        self.assertEqual(quote["best_bid"], Decimal("100.5"))
        self.assertEqual(quote["age_ms"], 50)
        self.assertIsNone(select_quote(cts, bid, ask, bid_size, ask_size, 999, 100))
        self.assertIsNone(select_quote(cts, bid, ask, bid_size, ask_size, 1400, 100))

    def test_select_quote_rejects_misaligned_arrays(self):
        with self.assertRaisesRegex(ValueError, "book_quote_arrays_misaligned"):
            select_quote([1000], [100], [101], [1], [], 1000)

    def test_long_and_short_executable_markout_include_both_sides(self):
        entry = {
            "best_bid": Decimal("99.9"), "best_ask": Decimal("100.1"),
        }
        exit_quote = {
            "best_bid": Decimal("100.2"), "best_ask": Decimal("100.4"),
        }
        long_bp = executable_markout_bp(1, entry, exit_quote)
        short_bp = executable_markout_bp(-1, entry, exit_quote)
        self.assertGreater(long_bp, 0)
        self.assertLess(short_bp, 0)
        self.assertAlmostEqual(float(long_bp), float((Decimal("100.2") / Decimal("100.1") - 1) * 10000), places=8)
        self.assertAlmostEqual(float(short_bp), float((Decimal("99.9") / Decimal("100.4") - 1) * 10000), places=8)
        with self.assertRaisesRegex(ValueError, "direction_must_be_minus_one_or_plus_one"):
            executable_markout_bp(0, entry, exit_quote)

    def test_depth_gate_requires_both_sides_to_support_fixed_notional(self):
        enough = {
            "best_bid": Decimal("100"), "best_ask": Decimal("101"),
            "best_bid_size": Decimal("2"), "best_ask_size": Decimal("2"),
        }
        too_thin = {**enough, "best_bid_size": Decimal("0.5")}
        self.assertTrue(quote_supports_notional(enough, Decimal("100")))
        self.assertFalse(quote_supports_notional(too_thin, Decimal("100")))

    def test_training_date_allowlist_excludes_holdout_and_later_day(self):
        self.assertEqual(validate_training_date("2026-12-26").isoformat(), "2026-12-26")
        for blocked in ("2026-12-30", "2026-12-31", "2027-01-01"):
            with self.subTest(date=blocked):
                with self.assertRaisesRegex(ValueError, "training_date_must_be_allowlisted"):
                    validate_training_date(blocked)

    def test_random_control_is_deterministic_and_binary(self):
        first = deterministic_random_direction("2026-12-26", "BTCUSDT", 1798243200000)
        second = deterministic_random_direction("2026-12-26", "BTCUSDT", 1798243200000)
        self.assertEqual(first, second)
        self.assertIn(first, (-1, 1))

    def test_minute_flow_uses_aggressor_side_and_exact_decimal_notional(self):
        start = int(datetime(2026, 12, 26, tzinfo=timezone.utc).timestamp())
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "trades.csv.gz"
            with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(
                    stream, fieldnames=["timestamp", "symbol", "side", "size", "price", "trdMatchID"]
                )
                writer.writeheader()
                writer.writerow({
                    "timestamp": str(start + 1), "symbol": "BTCUSDT",
                    "side": "Buy", "size": "0.2", "price": "100", "trdMatchID": "1",
                })
                writer.writerow({
                    "timestamp": str(start + 2), "symbol": "BTCUSDT",
                    "side": "Sell", "size": "0.1", "price": "100", "trdMatchID": "2",
                })
            flows = aggregate_minute_flows(path, "BTCUSDT")
        bucket = start * 1000 // 60000 * 60000
        self.assertEqual(flows[bucket], Decimal("10.0"))

    def test_minute_flow_rejects_empty_or_whitespace_match_ids(self):
        start = int(datetime(2026, 12, 26, tzinfo=timezone.utc).timestamp())
        for match_id in ("", "   ", "\\t"):
            with self.subTest(match_id=repr(match_id)), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "trades.csv.gz"
                with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(
                        stream, fieldnames=["timestamp", "symbol", "side", "size", "price", "trdMatchID"]
                    )
                    writer.writeheader()
                    writer.writerow({
                        "timestamp": str(start + 1), "symbol": "BTCUSDT",
                        "side": "Buy", "size": "0.2", "price": "100", "trdMatchID": match_id,
                    })
                    # A foreign-symbol row is excluded before validating its identifier.
                    writer.writerow({
                        "timestamp": str(start + 2), "symbol": "ETHUSDT",
                        "side": "Buy", "size": "0.2", "price": "100", "trdMatchID": "",
                    })
                with self.assertRaisesRegex(ValueError, "invalid_trade_match_id_during_markout"):
                    aggregate_minute_flows(path, "BTCUSDT")

    def test_future_exit_depth_is_reported_not_used_to_filter_samples(self):
        start = int(datetime(2026, 12, 26, tzinfo=timezone.utc).timestamp() * 1000)
        cts = array("Q", [start + 60_100, start + 61_100, start + 65_100, start + 90_100])
        bid = array("d", [100, 102, 103, 104])
        ask = array("d", [101, 103, 104, 105])
        bid_size = array("d", [2, 0.1, 0.1, 0.1])
        ask_size = array("d", [2, 0.1, 0.1, 0.1])
        result = compute_markouts(
            "2026-12-26", "BTCUSDT", {start: Decimal("500")},
            cts, bid, ask, bid_size, ask_size, latency_scenarios_ms=(100,),
        )
        for horizon in ("1000ms", "5000ms", "30000ms"):
            row = result["latency_scenarios"]["100ms"]["horizons"][horizon]
            self.assertEqual(row["signal"]["samples"], 1)
            self.assertEqual(row["exit_top_level_depth_sufficient_share"], 0)

    def test_last_minute_cannot_use_next_day_book_overhang(self):
        start = int(datetime(2026, 12, 26, tzinfo=timezone.utc).timestamp() * 1000)
        day_end = start + 86_400_000
        cts = array("Q", [day_end + 100])
        bid = array("d", [100])
        ask = array("d", [101])
        bid_size = array("d", [2])
        ask_size = array("d", [2])
        last_minute = day_end - 60_000
        result = compute_markouts(
            "2026-12-26", "BTCUSDT", {last_minute: Decimal("500")},
            cts, bid, ask, bid_size, ask_size,
        )
        for latency in ("100ms", "250ms", "500ms"):
            scenario = result["latency_scenarios"][latency]
            self.assertEqual(scenario["counts"]["nonzero_flow_minutes"], 1)
            self.assertEqual(scenario["counts"]["entry_quote_and_depth_eligible_minutes"], 0)
            self.assertEqual(scenario["counts"]["entry_target_outside_utc_day"], 1)
            for horizon in ("1000ms", "5000ms", "30000ms"):
                self.assertEqual(scenario["horizons"][horizon]["signal"]["samples"], 0)

    def test_predeclared_latency_stress_scenarios_are_reported(self):
        empty_u64 = array("Q")
        empty_double = array("d")
        result = compute_markouts(
            "2026-12-26", "BTCUSDT", {},
            empty_u64, empty_double, empty_double, empty_double, empty_double,
        )
        self.assertEqual(result["method"]["latency_stress_scenarios_ms"], [100, 250, 500])
        self.assertEqual(list(result["latency_scenarios"]), ["100ms", "250ms", "500ms"])

    def test_all_latency_stress_scenarios_get_same_synthetic_sample(self):
        start = int(datetime(2026, 12, 26, tzinfo=timezone.utc).timestamp() * 1000)
        latencies = (100, 250, 500)
        horizons = (1_000, 5_000, 30_000)
        offsets = sorted({
            60_000 + latency + extra
            for latency in latencies
            for extra in (0, *horizons)
        })
        cts = array("Q", [start + offset for offset in offsets])
        bid = array("d", [100 + index * 0.01 for index in range(len(offsets))])
        ask = array("d", [value + 0.1 for value in bid])
        bid_size = array("d", [2] * len(offsets))
        ask_size = array("d", [2] * len(offsets))
        result = compute_markouts(
            "2026-12-26", "BTCUSDT", {start: Decimal("500")},
            cts, bid, ask, bid_size, ask_size,
        )
        for latency in ("100ms", "250ms", "500ms"):
            scenario = result["latency_scenarios"][latency]
            self.assertEqual(scenario["counts"]["entry_quote_and_depth_eligible_minutes"], 1)
            for horizon in ("1000ms", "5000ms", "30000ms"):
                row = scenario["horizons"][horizon]
                self.assertEqual(row["signal"]["samples"], 1)
                self.assertEqual(row["exit_quote_rejected_for_staleness_or_absence"], 0)

    def test_compute_markouts_uses_minute_decisions_and_cost_hurdle(self):
        start = int(datetime(2026, 12, 26, tzinfo=timezone.utc).timestamp() * 1000)
        cts = array("Q", [
            start + 60_100, start + 61_100, start + 65_100, start + 90_100,
        ])
        bid = array("d", [100, 102, 103, 104])
        ask = array("d", [101, 103, 104, 105])
        bid_size = array("d", [2, 2, 2, 2])
        ask_size = array("d", [2, 2, 2, 2])
        result = compute_markouts(
            "2026-12-26", "BTCUSDT", {start: Decimal("500")},
            cts, bid, ask, bid_size, ask_size, latency_scenarios_ms=(100,),
        )
        scenario = result["latency_scenarios"]["100ms"]
        self.assertEqual(scenario["counts"]["nonzero_flow_minutes"], 1)
        self.assertEqual(scenario["counts"]["entry_quote_and_depth_eligible_minutes"], 1)
        for horizon in ("1000ms", "5000ms", "30000ms"):
            row = scenario["horizons"][horizon]
            self.assertEqual(row["signal"]["samples"], 1)
            self.assertEqual(row["always_long_control"]["samples"], 1)
            self.assertEqual(
                row["signal"]["gross_mean_bp"],
                row["always_long_control"]["gross_mean_bp"],
            )
            self.assertAlmostEqual(
                row["signal"]["net_after_fee_slippage_mean_bp"],
                row["signal"]["gross_mean_bp"] - 24,
                places=6,
            )


if __name__ == "__main__":
    unittest.main()
