"""Synthetic tests for causal Bybit top-of-book markout diagnostics."""
import io
import json
import unittest

from bybit_btc_trade_book_price_match import match_trade_book_streams


def book_message(kind, ts, cts, update_id, sequence, bids, asks):
    return json.dumps({
        "topic": "orderbook.200.BTCUSDT",
        "type": kind,
        "ts": ts,
        "cts": cts,
        "data": {
            "s": "BTCUSDT",
            "b": bids,
            "a": asks,
            "u": update_id,
            "seq": sequence,
        },
    })


def trade_csv():
    return io.StringIO(
        "timestamp,symbol,side,size,price,tickDirection,trdMatchID,"
        "grossValue,homeNotional,foreignNotional,RPI\n"
        "1.0000,BTCUSDT,Buy,1,102,PlusTick,1,102,1,102,0\n"
        "1.5000,BTCUSDT,Sell,1,101,MinusTick,2,101,1,101,0\n"
    )


def book_stream():
    return [
        book_message(
            "snapshot", 999, 998, 1, 10,
            [["100", "1"]], [["102", "1"]],
        ),
        # This event is before the 1s horizon for the Buy trade.
        book_message(
            "delta", 2000, 1999, 2, 11,
            [["100", "1"]], [["102", "1"]],
        ),
        # The next event is the first event at/after the 1s horizon.
        book_message(
            "delta", 2002, 2001, 3, 12,
            [["101", "1"]], [["103", "1"]],
        ),
        book_message(
            "snapshot", 3001, 3000, 4, 13,
            [["101", "1"]], [["103", "1"]],
        ),
    ]


class CausalMarkoutTests(unittest.TestCase):
    def test_uses_first_book_event_at_or_after_each_horizon(self):
        report = match_trade_book_streams(
            trade_csv(), book_stream(), depth=1,
            markout_horizons_ms=(500, 1000, 5000),
        )

        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 2)

        buy_1s = report["markouts"]["1000"]["by_side"]["Buy"]
        self.assertEqual(buy_1s["trades_considered"], 1)
        self.assertEqual(buy_1s["resolved_trades"], 1)
        self.assertEqual(buy_1s["unresolved_trades"], 0)
        self.assertEqual(buy_1s["mean_exit_quote_delay_ms"], 1.0)
        self.assertEqual(buy_1s["mean_entry_quote_age_ms"], 2.0)
        self.assertAlmostEqual(buy_1s["mean_gross_markout_bps"], (101 - 102) / 102 * 10000, places=4)
        self.assertAlmostEqual(
            buy_1s["mean_net_after_assumed_cost_bps"],
            buy_1s["mean_gross_markout_bps"] - 24,
            places=4,
        )

        sell_500ms = report["markouts"]["500"]["by_side"]["Sell"]
        self.assertEqual(sell_500ms["resolved_trades"], 1)
        self.assertEqual(sell_500ms["mean_exit_quote_delay_ms"], 1.0)
        self.assertAlmostEqual(
            sell_500ms["mean_gross_markout_bps"], (101 - 103) / 101 * 10000, places=4
        )

        # A 5s horizon lies beyond the final book event and is explicitly censored.
        for side in ("Buy", "Sell"):
            pending = report["markouts"]["5000"]["by_side"][side]
            self.assertEqual(pending["trades_considered"], 1)
            self.assertEqual(pending["resolved_trades"], 0)
            self.assertEqual(pending["unresolved_trades"], 1)
            self.assertIsNone(pending["mean_gross_markout_bps"])

    def test_rejects_unsorted_duplicate_or_nonpositive_horizons(self):
        for horizons in ((1000, 500), (500, 500), (0,), (True,), (1.5,)):
            with self.subTest(horizons=horizons):
                with self.assertRaises(ValueError):
                    match_trade_book_streams(
                        trade_csv(), book_stream(), depth=1,
                        markout_horizons_ms=horizons,
                    )

    def test_default_matcher_output_remains_without_markout_section(self):
        report = match_trade_book_streams(trade_csv(), book_stream(), depth=1)
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")
        self.assertNotIn("markouts", report)


if __name__ == "__main__":
    unittest.main()
