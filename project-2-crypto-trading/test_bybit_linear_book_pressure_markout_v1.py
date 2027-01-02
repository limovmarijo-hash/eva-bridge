import hashlib
import io
import json
import unittest
import zipfile
from decimal import Decimal

from bybit_linear_book_pressure_markout_v1 import (
    TRAINING_DATES,
    _day_bounds,
    build_target_times,
    collect_target_samples,
    compute_book_pressure_markouts,
    inspect_archive,
    _markout_bp,
    validate_training_date,
)
from project2_linear_training_sequence_audit import archive_specs


def book_event(kind, cts, update_id, sequence, bid_sizes=None, ask_sizes=None):
    if bid_sizes is None:
        bid_sizes = ("3", "2", "2", "1", "1")
    if ask_sizes is None:
        ask_sizes = ("1", "1", "1", "1", "1")
    bids = [[str(100 - index), size] for index, size in enumerate(bid_sizes)]
    asks = [[str(101 + index), size] for index, size in enumerate(ask_sizes)]
    return {
        "topic": "orderbook.200.BTCUSDT",
        "type": kind,
        "ts": cts,
        "cts": cts,
        "data": {
            "s": "BTCUSDT",
            "u": update_id,
            "seq": sequence,
            "b": bids if kind == "snapshot" else [["100", bid_sizes[0]]],
            "a": asks if kind == "snapshot" else [],
        },
    }


def sample(cts_ms, *, bid="100", ask="101", bid_size="2", ask_size="2",
           microprice="1", depth="-0.2"):
    return {
        "cts_ms": cts_ms,
        "best_bid": Decimal(bid),
        "best_ask": Decimal(ask),
        "best_bid_size": Decimal(bid_size),
        "best_ask_size": Decimal(ask_size),
        "microprice_displacement_bps": Decimal(microprice),
        "depth_imbalance": Decimal(depth),
    }


class BookPressureMarkoutTests(unittest.TestCase):
    def test_training_allowlist_and_fixed_target_schedule(self):
        self.assertEqual(
            TRAINING_DATES,
            frozenset({"2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29"}),
        )
        self.assertEqual(len(archive_specs()), 8)
        self.assertEqual({item["symbol"] for item in archive_specs()}, {"BTCUSDT", "SOLUSDT"})
        self.assertEqual({item["date"] for item in archive_specs()}, set(TRAINING_DATES))
        targets = build_target_times("2026-12-26")
        day_start, day_end = _day_bounds("2026-12-26")
        self.assertEqual(targets, sorted(set(targets)))
        self.assertIn(day_start, targets)
        self.assertTrue(all(day_start <= target < day_end for target in targets))
        with self.assertRaisesRegex(ValueError, "training_date_must_be_allowlisted"):
            validate_training_date("2026-12-30")

    def test_replay_samples_last_state_at_or_before_each_target(self):
        first = book_event("snapshot", 1_000, 1, 1)
        second = book_event(
            "delta", 2_000, 2, 2,
            bid_sizes=("4", "2", "2", "1", "1"),
        )
        stream = io.StringIO(
            json.dumps(first) + "\n" + json.dumps(second) + "\n"
        )
        result = collect_target_samples(stream, "BTCUSDT", [1_500, 2_500])
        self.assertEqual(result["event_count"], 2)
        self.assertEqual(result["snapshot_count"], 1)
        self.assertEqual(result["delta_count"], 1)
        self.assertEqual(result["samples"][1_500]["cts_ms"], 1_000)
        self.assertEqual(result["samples"][2_500]["cts_ms"], 2_000)
        self.assertIsInstance(
            result["samples"][1_500]["microprice_displacement_bps"], Decimal
        )
        self.assertIsInstance(result["samples"][2_500]["depth_imbalance"], Decimal)

    def test_decision_entry_exit_use_fixed_age_and_depth_gates(self):
        day_start, _ = _day_bounds("2026-12-26")
        decision = day_start
        samples = {
            decision: sample(decision - 100),
            decision + 100: sample(decision + 50),
            decision + 1_100: sample(
                decision + 1_050, bid="101", ask="102"
            ),
        }
        report = compute_book_pressure_markouts(
            "2026-12-26",
            "BTCUSDT",
            samples,
            decision_times=[decision],
            latency_scenarios_ms=(100,),
            horizons_ms=(1_000,),
        )
        scenario = report["latency_scenarios"]["100ms"]
        micro = scenario["microprice_displacement"]["horizons"]["1000ms"]
        depth = scenario["five_level_depth_imbalance"]["horizons"]["1000ms"]
        self.assertEqual(
            scenario["microprice_displacement"]["counts"]["eligible_decisions"], 1
        )
        self.assertEqual(micro["signal"]["samples"], 1)
        self.assertEqual(micro["signal"]["gross_mean_bp"], "0")
        self.assertEqual(micro["random_direction_control"]["samples"], 1)
        self.assertEqual(micro["always_long_control"]["samples"], 1)
        self.assertEqual(depth["signal"]["samples"], 1)
        self.assertLess(Decimal(depth["signal"]["gross_mean_bp"]), Decimal(0))

    def test_future_or_stale_quote_is_rejected_without_lookahead(self):
        day_start, _ = _day_bounds("2026-12-26")
        decision = day_start
        for invalid_cts in (decision + 1, decision - 251):
            with self.subTest(invalid_cts=invalid_cts):
                samples = {
                    decision: sample(invalid_cts),
                    decision + 100: sample(decision + 50),
                    decision + 1_100: sample(decision + 1_050, bid="101", ask="102"),
                }
                report = compute_book_pressure_markouts(
                    "2026-12-26",
                    "BTCUSDT",
                    samples,
                    decision_times=[decision],
                    latency_scenarios_ms=(100,),
                    horizons_ms=(1_000,),
                )
                counts = report["latency_scenarios"]["100ms"]["microprice_displacement"]["counts"]
                self.assertEqual(counts["decision_quote_rejected"], 1)
                self.assertEqual(counts["eligible_decisions"], 0)

    def test_inspect_archive_verifies_sha_and_replays_zip_member(self):
        event = book_event("snapshot", 1_000, 1, 1)
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("orderbook.jsonl", json.dumps(event) + "\n")
        archive_bytes = payload.getvalue()

        class Response(io.BytesIO):
            status = 200

        def opener(request, *, timeout):
            self.assertEqual(timeout, 180)
            self.assertEqual(request.full_url, "https://example.invalid/archive.zip")
            return Response(archive_bytes)

        spec = {
            "url": "https://example.invalid/archive.zip",
            "date": "2026-12-26",
            "symbol": "BTCUSDT",
            "expected_size": len(archive_bytes),
            "expected_sha256": hashlib.sha256(archive_bytes).hexdigest(),
        }
        report, samples = inspect_archive(spec, [1_000], opener=opener)

        self.assertEqual(report["archive_bytes"], len(archive_bytes))
        self.assertEqual(report["archive_sha256"], spec["expected_sha256"])
        self.assertTrue(report["zip_crc_checked"])
        self.assertEqual(report["replay_event_count"], 1)
        self.assertEqual(report["target_count"], 1)
        self.assertEqual(samples[1_000]["cts_ms"], 1_000)

    def test_entry_notional_gate_rejects_thin_quote(self):
        day_start, _ = _day_bounds("2026-12-26")
        decision = day_start
        samples = {
            decision: sample(decision - 100),
            decision + 100: sample(decision + 50, bid_size="0.5", ask_size="0.5"),
            decision + 1_100: sample(decision + 1_050, bid="101", ask="102"),
        }
        report = compute_book_pressure_markouts(
            "2026-12-26",
            "BTCUSDT",
            samples,
            decision_times=[decision],
            latency_scenarios_ms=(100,),
            horizons_ms=(1_000,),
        )
        counts = report["latency_scenarios"]["100ms"]["microprice_displacement"]["counts"]
        self.assertEqual(counts["entry_depth_rejected"], 1)
        self.assertEqual(counts["eligible_decisions"], 0)


    def test_short_markout_uses_entry_bid_as_return_denominator(self):
        entry = sample(1_000, bid="100", ask="101")
        exit_quote = sample(2_000, bid="98", ask="99")
        self.assertEqual(_markout_bp(-1, entry, exit_quote), Decimal("100"))


if __name__ == "__main__":
    unittest.main()
