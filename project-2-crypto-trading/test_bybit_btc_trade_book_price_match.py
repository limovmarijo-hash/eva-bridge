import io
import json
import unittest

from bybit_btc_trade_book_price_match import match_trade_book_streams


def book_message(kind, ts, cts, update_id, sequence, bids, asks):
    return {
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
    }


class BybitBtcTradeBookPriceMatchTests(unittest.TestCase):
    def _book_lines(self, final_ask_size="2.5"):
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [["100", "1.5"]], [["101", "0"], ["102", "2.5"]]),
            book_message("snapshot", 1200, 1200, 3, 12,
                         [["100", "1.5"]], [["102", final_ask_size]]),
        ]
        return [json.dumps(item) for item in messages]

    def test_trade_uses_cts_not_ts_when_book_event_clocks_diverge(self):
        # The exchange event's cts is the book-availability clock. A later
        # transport ts must not delay application of the already-effective delta.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1300, 1100, 2, 11,
                         [], [["101", "0"], ["102", "1"]]),
            # A matching replacement snapshot closes the full-audit evidence
            # window without changing which book was available at trade cts.
            book_message("snapshot", 1400, 1200, 3, 12,
                         [["100", "1"]], [["102", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.250,BTCUSDT,Buy,0.1,102,id-cts-before-ts\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(report["trade"]["trades_before_first_book"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(buy["trades"], 1)
        self.assertEqual(buy["price_in_opposite_book"], 1)
        self.assertEqual(buy["quote_age_ms_sum"], 50)
        self.assertEqual(report["book"]["delta_price_updates"], 2)
        self.assertTrue(report["book"]["snapshot_comparisons"][0]["matches"])
        # The matching replacement snapshot completes the audit evidence;
        # the trade uses the matching replacement at cts=1200, after the cts=1100 delta.
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")

    def test_matches_buy_and_sell_prices_to_preceding_opposite_book(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID,RPI\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1,0\n"
            "1.250,BTCUSDT,Buy,0.2,102,id-2,0\n"
            "1.260,BTCUSDT,Sell,0.3,100,id-3,0\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")
        self.assertTrue(report["trade"]["gzip_crc_checked"])
        self.assertTrue(report["book"]["zip_crc_checked"])
        self.assertEqual(report["trade"]["row_count"], 3)
        self.assertEqual(report["trade"]["trades_before_first_book"], 0)
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 3)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 1)
        self.assertEqual(report["trade"]["by_side"]["Buy"]["price_in_opposite_book"], 2)
        self.assertEqual(report["trade"]["by_side"]["Sell"]["price_in_opposite_book"], 1)
        self.assertEqual(report["trade"]["by_side"]["Buy"]["price_at_best_opposite"], 2)
        self.assertEqual(report["trade"]["by_side"]["Sell"]["price_at_best_opposite"], 1)
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertEqual(report["book"]["zero_size_deletions"], 1)
        self.assertEqual(report["book"]["deletion_misses"], 0)

    def test_trade_between_last_delta_and_replacement_snapshot_is_excluded(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.150,BTCUSDT,Buy,0.1,102,id-uncertain\n"
            "1.250,BTCUSDT,Buy,0.1,102,id-after-snapshot\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 1)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(report["trade"]["by_side"]["Buy"]["trades"], 1)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 1)
        self.assertEqual(len(report["book"]["snapshot_replacement_boundaries"]), 1)
        boundary = report["book"]["snapshot_replacement_boundaries"][0]
        self.assertEqual(boundary["previous_event"]["type"], "delta")
        self.assertEqual(boundary["previous_event"]["cts"], 1100)
        self.assertEqual(boundary["snapshot_event"]["type"], "snapshot")
        self.assertEqual(boundary["snapshot_event"]["cts"], 1200)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_snapshot_replacement_uncertain_interval_is_open_at_both_cts_boundaries(self):
        # A trade at the last applied event's cts belongs to that known book;
        # a trade at the replacement snapshot's cts uses the replacement book.
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.100,BTCUSDT,Buy,0.1,102,id-at-previous-event-cts\n"
            "1.200,BTCUSDT,Buy,0.1,102,id-at-replacement-snapshot-cts\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)

        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 2)
        self.assertEqual(report["trade"]["by_side"]["Buy"]["trades"], 2)
        self.assertEqual(report["trade"]["by_side"]["Buy"]["quote_age_ms_sum"], 0)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 1)
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")

    def test_trade_at_replacement_snapshot_cts_uses_replacement_book_not_previous_book(self):
        # Deliberately change the replacement snapshot's ask so this test can
        # distinguish the book selected at the exact boundary. The snapshot
        # comparison is expected to require review because it differs from the
        # replayed pre-boundary book; the trade attribution itself is isolated.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [], [["101", "0"], ["102", "1"]]),
            book_message("snapshot", 1200, 1200, 3, 12,
                         [["100", "1"]], [["103", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.100,BTCUSDT,Buy,0.1,102,id-previous-book\n"
            "1.200,BTCUSDT,Buy,0.1,103,id-replacement-book\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 2)
        self.assertEqual(buy["trades"], 2)
        self.assertEqual(buy["price_in_opposite_book"], 2)
        self.assertEqual(buy["price_at_best_opposite"], 2)
        self.assertEqual(buy["quote_age_ms_sum"], 0)
        self.assertFalse(report["book"]["snapshot_comparisons"][-1]["matches"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_sell_trade_at_replacement_snapshot_cts_uses_replacement_bid_not_previous_bid(self):
        # Mirror the buy-side boundary with a distinct replacement bid so
        # Sell attribution must use the authoritative replacement snapshot.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [], [["101", "0"], ["102", "1"]]),
            book_message("snapshot", 1200, 1200, 3, 12,
                         [["99", "1"]], [["102", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.100,BTCUSDT,Sell,0.1,100,id-previous-bid\n"
            "1.200,BTCUSDT,Sell,0.1,99,id-replacement-bid\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        sell = report["trade"]["by_side"]["Sell"]
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 2)
        self.assertEqual(sell["trades"], 2)
        self.assertEqual(sell["price_in_opposite_book"], 2)
        self.assertEqual(sell["price_at_best_opposite"], 2)
        self.assertEqual(sell["quote_age_ms_sum"], 0)
        self.assertFalse(report["book"]["snapshot_comparisons"][-1]["matches"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_trade_at_shared_delta_and_replacement_snapshot_cts_uses_last_snapshot(self):
        # A delta and its replacement snapshot can share one cts. Both events
        # must be applied before a trade at that cts; the snapshot is authoritative.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [], [["101", "0"], ["102", "1"]]),
            book_message("snapshot", 1100, 1100, 3, 12,
                         [["99", "1"]], [["103", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.100,BTCUSDT,Buy,0.1,103,id-shared-cts-replacement-snapshot\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(buy["trades"], 1)
        self.assertEqual(buy["price_in_opposite_book"], 1)
        self.assertEqual(buy["price_at_best_opposite"], 1)
        self.assertEqual(buy["quote_age_ms_sum"], 0)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 1)
        boundary = report["book"]["snapshot_replacement_boundaries"][0]
        self.assertEqual(boundary["previous_event"]["type"], "delta")
        self.assertEqual(boundary["previous_event"]["cts"], 1100)
        self.assertEqual(boundary["snapshot_event"]["type"], "snapshot")
        self.assertEqual(boundary["snapshot_event"]["cts"], 1100)
        self.assertFalse(report["book"]["snapshot_comparisons"][0]["matches"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_sell_trade_at_shared_delta_and_replacement_snapshot_cts_uses_last_snapshot(self):
        # The Sell-side counterpart must attribute against the replacement bid
        # when a delta and authoritative snapshot share the trade's cts.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [["100", "0"], ["98", "1"]], []),
            book_message("snapshot", 1100, 1100, 3, 12,
                         [["97", "1"]], [["103", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.100,BTCUSDT,Sell,0.1,97,id-shared-cts-sell-replacement-snapshot\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        sell = report["trade"]["by_side"]["Sell"]
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(sell["trades"], 1)
        self.assertEqual(sell["price_in_opposite_book"], 1)
        self.assertEqual(sell["price_at_best_opposite"], 1)
        self.assertEqual(sell["quote_age_ms_sum"], 0)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 1)
        boundary = report["book"]["snapshot_replacement_boundaries"][0]
        self.assertEqual(boundary["previous_event"]["type"], "delta")
        self.assertEqual(boundary["previous_event"]["cts"], 1100)
        self.assertEqual(boundary["snapshot_event"]["type"], "snapshot")
        self.assertEqual(boundary["snapshot_event"]["cts"], 1100)
        self.assertFalse(report["book"]["snapshot_comparisons"][0]["matches"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_trade_at_shared_snapshot_then_delta_cts_uses_later_delta(self):
        # The stream order remains authoritative when a replacement snapshot
        # and a later delta share cts: both are applied before the trade.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1100, 1100, 2, 11,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 3, 12,
                         [], [["101", "0"], ["104", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.100,BTCUSDT,Buy,0.1,104,id-shared-cts-snapshot-then-delta\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(buy["trades"], 1)
        self.assertEqual(buy["price_in_opposite_book"], 1)
        self.assertEqual(buy["price_at_best_opposite"], 1)
        self.assertEqual(buy["quote_age_ms_sum"], 0)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 1)
        boundary = report["book"]["snapshot_replacement_boundaries"][0]
        self.assertEqual(boundary["previous_event"]["type"], "snapshot")
        self.assertEqual(boundary["previous_event"]["cts"], 1000)
        self.assertEqual(boundary["snapshot_event"]["cts"], 1100)
        self.assertTrue(report["book"]["snapshot_comparisons"][0]["matches"])
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")


    def test_sell_trade_at_shared_snapshot_then_delta_cts_uses_later_delta(self):
        # The Sell-side counterpart proves stream order when a replacement
        # snapshot is followed by a delta at the same cts: use the final bid.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1100, 1100, 2, 11,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 3, 12,
                         [["100", "0"], ["97", "1"]], []),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.100,BTCUSDT,Sell,0.1,97,id-shared-cts-snapshot-then-delta-sell\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        sell = report["trade"]["by_side"]["Sell"]
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(sell["trades"], 1)
        self.assertEqual(sell["price_in_opposite_book"], 1)
        self.assertEqual(sell["price_at_best_opposite"], 1)
        self.assertEqual(sell["quote_age_ms_sum"], 0)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 1)
        boundary = report["book"]["snapshot_replacement_boundaries"][0]
        self.assertEqual(boundary["previous_event"]["type"], "snapshot")
        self.assertEqual(boundary["previous_event"]["cts"], 1000)
        self.assertEqual(boundary["snapshot_event"]["cts"], 1100)
        self.assertTrue(report["book"]["snapshot_comparisons"][0]["matches"])
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")


    def test_counts_trades_before_first_snapshot_without_fabricating_book_state(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "0.500,BTCUSDT,Buy,0.1,101,id-0\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [["100", "1.5"]], [["101", "1"]]),
            book_message("snapshot", 1200, 1200, 3, 12,
                         [["100", "1.5"]], [["101", "1"]]),
        ]
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )
        self.assertEqual(report["trade"]["trades_before_first_book"], 1)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)

    def test_update_id_reset_snapshot_establishes_new_comparison_epoch(self):
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11,
                         [["100", "2"]], [["101", "0"], ["102", "2"]]),
            # A reset snapshot starts a new update-ID epoch; its book must not
            # be compared with the state from the previous epoch.
            book_message("snapshot", 1200, 1200, 1, 12,
                         [["99", "3"]], [["100", "4"]]),
            book_message("delta", 1300, 1300, 2, 13,
                         [["99", "5"]], [["100", "0"], ["101", "6"]]),
            book_message("snapshot", 1400, 1400, 3, 14,
                         [["99", "5"]], [["101", "6"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.250,BTCUSDT,Buy,0.1,100,id-reset-boundary\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )
        self.assertEqual(report["book"]["reset_snapshots"], 1)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 2)
        self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 0)
        self.assertEqual(report["book"]["snapshot_update_ids_skipped"], 0)
        self.assertEqual(report["book"]["snapshot_update_id_gap_contexts"], [])
        self.assertTrue(report["book_checks_passed"])
        self.assertEqual(report["book"]["snapshot_comparison_skips"], [{
            "reason": "update_id_reset_boundary",
            "snapshot_event": {
                "type": "snapshot", "ts": 1200, "cts": 1200,
                "update_id": 1, "sequence": 12,
            },
            "previous_event": {
                "type": "delta", "ts": 1100, "cts": 1100,
                "update_id": 101, "sequence": 11,
            },
        }])
        self.assertEqual(len(report["book"]["snapshot_comparisons"]), 1)
        self.assertTrue(report["book"]["all_snapshot_comparisons_match"])
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")

    def test_trade_before_update_id_reset_snapshot_is_uncertain_but_after_uses_new_epoch(self):
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11,
                         [["100", "2"]], [["101", "0"], ["102", "2"]]),
            # The reset starts a new update-ID epoch; the interval before it
            # cannot be attributed to either the old or the new book.
            book_message("snapshot", 1200, 1200, 1, 12,
                         [["99", "3"]], [["100", "4"]]),
            book_message("delta", 1300, 1300, 2, 13,
                         [["99", "5"]], [["100", "0"], ["101", "6"]]),
            book_message("snapshot", 1400, 1400, 3, 14,
                         [["99", "5"]], [["101", "6"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.150,BTCUSDT,Buy,0.1,100,id-before-reset-snapshot\n"
            "1.250,BTCUSDT,Buy,0.1,100,id-after-reset-snapshot\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        self.assertEqual(report["book"]["reset_snapshots"], 1)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 2)
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 1)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(report["trade"]["by_side"]["Buy"]["trades"], 1)
        self.assertEqual(report["trade"]["by_side"]["Buy"]["price_in_opposite_book"], 1)
        self.assertTrue(report["book"]["all_snapshot_comparisons_match"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_non_reset_intermediate_snapshot_mismatch_remains_review_required(self):
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [["100", "2"]], [["101", "0"], ["102", "2"]]),
            # Same update-ID epoch, but the checkpoint is deliberately wrong.
            book_message("snapshot", 1200, 1200, 3, 12,
                         [["100", "2"]], [["102", "9"]]),
            book_message("delta", 1250, 1250, 4, 13,
                         [], [["102", "2"]]),
            book_message("snapshot", 1300, 1300, 5, 14,
                         [["100", "2"]], [["102", "2"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.150,BTCUSDT,Buy,0.1,102,id-intermediate-snapshot\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )
        self.assertFalse(report["book"]["snapshot_comparisons"][0]["matches"])
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 1)
        comparison = report["book"]["snapshot_comparisons"][0]
        self.assertEqual(comparison["previous_event"], {
            "type": "delta", "ts": 1100, "cts": 1100,
            "update_id": 2, "sequence": 11,
        })
        self.assertEqual(comparison["snapshot_event"], {
            "type": "snapshot", "ts": 1200, "cts": 1200,
            "update_id": 3, "sequence": 12,
        })
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertFalse(report["book"]["all_snapshot_comparisons_match"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_non_reset_snapshot_update_id_jump_is_reported_without_waiving_mismatch(self):
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [["100", "2"]], [["101", "0"], ["102", "2"]]),
            # A non-reset snapshot jumps over two update IDs. Keep the comparison
            # strict, but expose the discontinuity separately from delta gaps.
            book_message("snapshot", 1200, 1200, 5, 12,
                         [["100", "2"]], [["102", "9"]]),
            book_message("delta", 1250, 1250, 6, 13,
                         [], [["102", "2"]]),
            book_message("snapshot", 1300, 1300, 7, 14,
                         [["100", "2"]], [["102", "2"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.150,BTCUSDT,Buy,0.1,102,id-snapshot-update-gap\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )
        self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 1)
        self.assertEqual(report["book"]["snapshot_update_ids_skipped"], 2)
        self.assertEqual(report["book"]["update_id_gap_events"], 0)
        contexts = report["book"]["snapshot_update_id_gap_contexts"]
        self.assertEqual(len(contexts), 1)
        context = contexts[0]
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in context["previous_events"]],
            [("snapshot", 1), ("delta", 2)],
        )
        self.assertEqual(
            (context["snapshot_event"]["type"], context["snapshot_event"]["update_id"]),
            ("snapshot", 5),
        )
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in context["following_events"]],
            [("delta", 6), ("snapshot", 7)],
        )
        self.assertEqual(context["snapshot_event"]["update_id_delta"], 3)
        self.assertEqual(context["snapshot_event"]["sequence_delta"], 1)
        self.assertEqual(context["snapshot_event"]["cts_delta_ms"], 100)
        self.assertFalse(report["book"]["snapshot_comparisons"][0]["matches"])
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertFalse(report["book"]["all_snapshot_comparisons_match"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")



    def test_matching_non_reset_snapshot_after_update_id_gap_still_requires_review(self):
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [["100", "2"]], [["101", "0"], ["102", "2"]]),
            # Even a matching checkpoint cannot prove the missing intermediate
            # states were available to trade matching during the gap.
            book_message("snapshot", 1200, 1200, 5, 12,
                         [["100", "2"]], [["102", "2"]]),
            book_message("snapshot", 1300, 1300, 6, 13,
                         [["100", "2"]], [["102", "2"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.350,BTCUSDT,Buy,0.1,102,id-matching-snapshot-gap\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )
        self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 1)
        self.assertEqual(report["book"]["snapshot_update_ids_skipped"], 2)
        self.assertTrue(report["book"]["snapshot_comparisons"][0]["matches"])
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertFalse(report["book_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_final_snapshot_mismatch_is_review_required(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        report = match_trade_book_streams(
            trades, self._book_lines(final_ask_size="2.6"), depth=1
        )
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")
        self.assertFalse(report["book"]["final_snapshot_matches"])
        self.assertEqual(
            report["book"]["snapshot_comparisons"][-1]["ask"]["size_mismatch_count"], 1
        )

    def test_price_absence_is_reported_but_not_called_a_fill_failure(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,99,id-1\n"
        )
        report = match_trade_book_streams(
            trades, self._book_lines(), depth=1
        )
        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(buy["price_in_opposite_book"], 0)
        self.assertEqual(buy["price_at_best_opposite"], 0)
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")

    def test_preserves_raw_rpi_values_without_interpreting_them(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID,RPI\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1,0\n"
            "1.060,BTCUSDT,Sell,0.1,100,id-2,1\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertEqual(report["trade"]["rpi_value_counts"], {"0": 1, "1": 1})

    def test_invalid_trade_row_is_counted(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
            "1.060,BTCUSDT,Hold,0.1,101,id-2\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertEqual(report["trade"]["invalid_rows"], 1)
        self.assertEqual(report["trade_checks_passed"], False)


    def test_all_book_events_at_trade_cts_are_applied_before_trade(self):
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [], [["101", "0"], ["102", "1"]]),
            book_message("delta", 1100, 1100, 3, 12,
                         [], [["102", "0"], ["103", "1"]]),
            book_message("delta", 1200, 1200, 4, 13,
                         [], [["103", "0"], ["104", "1"]]),
            book_message("snapshot", 1300, 1300, 5, 14,
                         [["100", "1"]], [["104", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.100,BTCUSDT,Buy,0.1,103,id-equal-cts\n"
            "1.200,BTCUSDT,Buy,0.1,104,id-next-equal-cts\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")
        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(buy["trades"], 2)
        self.assertEqual(buy["price_in_opposite_book"], 2)
        self.assertEqual(buy["price_at_best_opposite"], 2)
        self.assertEqual(report["book"]["cts_regressions"], 0)
        self.assertTrue(report["book"]["final_snapshot_matches"])

    def test_malformed_book_event_forces_review_required(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        report = match_trade_book_streams(
            trades, ["not-json", *self._book_lines()], depth=1
        )
        self.assertEqual(report["book"]["parse_errors"], 1)
        self.assertTrue(report["trade_checks_passed"])
        self.assertFalse(report["book_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_malformed_trailing_book_event_forces_review_required(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        # The malformed event occurs after the final trade and after the
        # end-of-day snapshot. The EOF drain must still record it.
        book_lines = [*self._book_lines(), "not-json"]
        report = match_trade_book_streams(trades, book_lines, depth=1)
        self.assertEqual(report["book"]["snapshot_count"], 2)
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertEqual(report["book"]["parse_errors"], 1)
        self.assertFalse(report["book_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_book_clock_and_sequence_fields_must_be_json_integers(self):
        trades_text = (
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        invalid_fields = (
            ("ts", True, "message"),
            ("cts", 1200.75, "message"),
            ("u", "4", "data"),
            ("seq", False, "data"),
        )
        for field, invalid_value, section in invalid_fields:
            with self.subTest(field=field, value=invalid_value):
                event = book_message("delta", 1300, 1300, 4, 13, [], [])
                target = event if section == "message" else event["data"]
                target[field] = invalid_value
                report = match_trade_book_streams(
                    io.StringIO(trades_text),
                    [*self._book_lines(), json.dumps(event)],
                    depth=1,
                )
                self.assertEqual(report["book"]["missing_fields"], 1)
                self.assertTrue(report["book"]["final_snapshot_matches"])
                self.assertFalse(report["book_checks_passed"])
                self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_duplicate_json_object_key_in_trailing_book_event_forces_review_required(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        duplicate_event = json.dumps(book_message("delta", 1300, 1300, 4, 13, [], []))
        duplicate_event = duplicate_event[:-1] + ',"type":"snapshot"}'
        report = match_trade_book_streams(
            trades, [*self._book_lines(), duplicate_event], depth=1
        )
        self.assertEqual(report["book"]["snapshot_count"], 2)
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertEqual(report["book"]["parse_errors"], 1)
        self.assertFalse(report["book_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")



    def test_duplicate_json_object_key_inside_nested_book_data_forces_review_required(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        nested_duplicate = json.dumps(
            book_message("snapshot", 1300, 1300, 4, 13, [], [])
        ).replace(
            '"s": "BTCUSDT"',
            '"s": "BTCUSDT", "s": "ETHUSDT"',
            1,
        )
        self.assertIn('"s": "BTCUSDT", "s": "ETHUSDT"', nested_duplicate)
        report = match_trade_book_streams(
            trades, [*self._book_lines(), nested_duplicate], depth=1
        )
        self.assertEqual(report["book"]["snapshot_count"], 2)
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertEqual(report["book"]["parse_errors"], 1)
        self.assertFalse(report["book_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_escaped_equivalent_nested_json_key_is_rejected_as_duplicate(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        escaped_duplicate = json.dumps(
            book_message("snapshot", 1300, 1300, 4, 13, [], [])
        ).replace(
            '"s": "BTCUSDT"',
            r'"s": "BTCUSDT", "\u0073": "ETHUSDT"',
            1,
        )
        self.assertIn(r'"\u0073": "ETHUSDT"', escaped_duplicate)
        report = match_trade_book_streams(
            trades, [*self._book_lines(), escaped_duplicate], depth=1
        )
        self.assertEqual(report["book"]["snapshot_count"], 2)
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertEqual(report["book"]["parse_errors"], 1)
        self.assertFalse(report["book_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")



    def test_escaped_equivalent_top_level_json_key_is_rejected_as_duplicate(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        escaped_duplicate = json.dumps(
            book_message("snapshot", 1300, 1300, 4, 13, [], [])
        ).replace(
            '"type": "snapshot"',
            r'"type": "snapshot", "\u0074ype": "delta"',
            1,
        )
        self.assertIn(r'"\u0074ype": "delta"', escaped_duplicate)
        report = match_trade_book_streams(
            trades, [*self._book_lines(), escaped_duplicate], depth=1
        )
        self.assertEqual(report["book"]["snapshot_count"], 2)
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertEqual(report["book"]["parse_errors"], 1)
        self.assertFalse(report["book_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")



    def test_duplicate_required_trade_csv_header_forces_review_required(self):
        # DictReader otherwise silently keeps the last value for a duplicate name.
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,999,id-1\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertEqual(report["trade"]["duplicate_columns"], ["price"])
        self.assertEqual(report["trade"]["missing_columns"], [])
        self.assertFalse(report["trade"]["schema_ok"])
        self.assertEqual(report["trade"]["row_count"], 0)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_surplus_trade_csv_field_is_rejected(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,id-1,unexpected\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertTrue(report["trade"]["schema_ok"])
        self.assertEqual(report["trade"]["row_count"], 1)
        self.assertEqual(report["trade"]["invalid_rows"], 1)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 0)
        self.assertFalse(report["trade_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_missing_trailing_trade_csv_fields_are_rejected(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertTrue(report["trade"]["schema_ok"])
        self.assertEqual(report["trade"]["row_count"], 1)
        self.assertEqual(report["trade"]["invalid_rows"], 1)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 0)
        self.assertFalse(report["trade_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_blank_or_whitespace_trade_match_ids_are_rejected(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,\n"
            "1.060,BTCUSDT,Sell,0.1,100,   \n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertEqual(report["trade"]["row_count"], 2)
        self.assertEqual(report["trade"]["invalid_rows"], 2)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 0)
        self.assertFalse(report["trade_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_malformed_quoted_trade_csv_fails_closed(self):
        trades = io.StringIO(
            'timestamp,symbol,side,size,price,trdMatchID\n'
            '1.050,BTCUSDT,Buy,0.1,101,"unterminated\n'
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertEqual(report["trade"]["row_count"], 1)
        self.assertEqual(report["trade"]["invalid_rows"], 1)
        self.assertEqual(report["trade"]["csv_parse_errors"], 1)
        self.assertFalse(report["trade"]["trade_stream_fully_consumed"])
        self.assertFalse(report["trade"]["gzip_crc_checked"])
        self.assertTrue(report["book"]["zip_crc_checked"])
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 0)
        self.assertFalse(report["trade_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_malformed_quoted_trade_csv_header_fails_closed(self):
        # DictReader parses fieldnames lazily; strict header errors must be
        # reported as schema failures rather than escaping the audit.
        trades = io.StringIO(
            '"timestamp,symbol,side,size,price,trdMatchID\n'
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        self.assertEqual(report["trade"]["header"], [])
        self.assertEqual(
            report["trade"]["missing_columns"],
            ["price", "side", "size", "symbol", "timestamp", "trdMatchID"],
        )
        self.assertFalse(report["trade"]["schema_ok"])
        self.assertEqual(report["trade"]["row_count"], 0)
        self.assertEqual(report["trade"]["invalid_rows"], 0)
        self.assertEqual(report["trade"]["csv_parse_errors"], 1)
        self.assertEqual(report["trade"]["header_parse_errors"], 1)
        self.assertFalse(report["trade"]["trade_stream_fully_consumed"])
        self.assertFalse(report["trade"]["gzip_crc_checked"])
        self.assertFalse(report["book"]["book_stream_fully_consumed"])
        self.assertFalse(report["book"]["zip_crc_checked"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")



    def test_corrupt_gzip_trailer_crc_is_rejected_at_eof(self):
        import gzip

        payload = (
            b"timestamp,symbol,side,size,price,trdMatchID\n"
            b"1.050,BTCUSDT,Buy,0.1,101,id-1\n"
        )
        compressed = bytearray(gzip.compress(payload))
        compressed[-8] ^= 0x01  # Corrupt the stored CRC32, not the payload.
        with gzip.GzipFile(fileobj=io.BytesIO(compressed), mode="rb") as raw:
            with io.TextIOWrapper(raw, encoding="utf-8", newline="") as trades:
                with self.assertRaises(gzip.BadGzipFile):
                    match_trade_book_streams(trades, self._book_lines(), depth=1)

    def test_corrupt_zip_member_crc_is_rejected_at_eof(self):
        import zipfile

        payload = ("\n".join(self._book_lines()) + "\n").encode("utf-8")
        archive_buffer = io.BytesIO()
        with zipfile.ZipFile(archive_buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("book.jsonl", payload)

        corrupted = bytearray(archive_buffer.getvalue())
        central_directory = corrupted.find(b"PK\x01\x02")
        self.assertGreaterEqual(central_directory, 0)
        # Central-directory CRC32 is at offset 16; leave compressed bytes intact.
        corrupted[central_directory + 16] ^= 0x01

        with zipfile.ZipFile(io.BytesIO(corrupted), "r") as archive:
            with archive.open("book.jsonl", "r") as raw:
                with io.TextIOWrapper(raw, encoding="utf-8") as book_lines:
                    trades = io.StringIO(
                        "timestamp,symbol,side,size,price,trdMatchID\n"
                        "1.050,BTCUSDT,Buy,0.1,101,id-1\n"
                    )
                    with self.assertRaises(zipfile.BadZipFile):
                        match_trade_book_streams(trades, book_lines, depth=1)

    def test_malformed_csv_before_eof_does_not_claim_gzip_crc_validation(self):
        import gzip

        payload = (
            b"timestamp,symbol,side,size,price,trdMatchID\n"
            b'1.050,BTCUSDT,"Buy"x,0.1,101,id-1\n'
            b"2.050,BTCUSDT,Buy,0.1,101,id-2\n"
        )
        compressed = bytearray(gzip.compress(payload))
        compressed[-8] ^= 0x01  # The unread trailer CRC is deliberately corrupt.

        with gzip.GzipFile(fileobj=io.BytesIO(compressed), mode="rb") as raw:
            with io.TextIOWrapper(raw, encoding="utf-8", newline="") as trades:
                report = match_trade_book_streams(
                    trades, self._book_lines(), depth=1
                )

        self.assertEqual(report["trade"]["csv_parse_errors"], 1)
        self.assertFalse(report["trade"]["trade_stream_fully_consumed"])
        self.assertFalse(report["trade"]["gzip_crc_checked"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_unapplied_delta_does_not_set_book_event_time_metrics(self):
        messages = [
            book_message("delta", 1100, 1100, 2, 9,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1200, 1200, 2, 11,
                         [["100", "1.5"]], [["101", "1"]]),
            book_message("snapshot", 1300, 1300, 3, 12,
                         [["100", "1.5"]], [["101", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.250,BTCUSDT,Buy,0.1,101,id-unapplied-delta\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")
        self.assertEqual(report["book"]["parse_errors"], 1)
        self.assertEqual(report["book"]["timestamp_regressions"], 0)
        self.assertEqual(report["book"]["cts_regressions"], 0)
        self.assertEqual(report["book"]["first_ts"], 1000)
        self.assertEqual(report["book"]["first_cts"], 1000)
        self.assertEqual(report["book"]["last_ts"], 1300)
        self.assertEqual(report["book"]["last_cts"], 1300)

    def test_freshness_windows_are_inclusive_and_nested_at_every_boundary(self):
        # Exercise the exact inclusive boundary for every configured window.
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.010,BTCUSDT,Buy,0.1,102,id-age-10\n"
            "1.050,BTCUSDT,Buy,0.1,102,id-age-50\n"
            "1.100,BTCUSDT,Buy,0.1,102,id-age-zero\n"
            "1.200,BTCUSDT,Buy,0.1,102,id-age-zero-2\n"
            "1.210,BTCUSDT,Buy,0.1,102,id-age-10-2\n"
            "1.250,BTCUSDT,Buy,0.1,102,id-age-50-2\n"
            "1.300,BTCUSDT,Buy,0.1,102,id-age-100\n"
            "1.450,BTCUSDT,Buy,0.1,102,id-age-250\n"
            "1.700,BTCUSDT,Buy,0.1,102,id-age-500\n"
            "2.200,BTCUSDT,Buy,0.1,102,id-age-1000\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)
        freshness = report["trade"]["by_side"]["Buy"]["freshness"]

        expected_trade_counts = {
            "10": 4,
            "50": 6,
            "100": 7,
            "250": 8,
            "500": 9,
            "1000": 10,
        }
        self.assertEqual(
            {window: counts["trades"] for window, counts in freshness.items()},
            expected_trade_counts,
        )
        counts = [freshness[str(window)]["trades"]
                  for window in (10, 50, 100, 250, 500, 1000)]
        self.assertEqual(counts, sorted(counts))
        self.assertEqual(report["trade"]["by_side"]["Buy"]["quote_age_ms_max"], 1000)

    def test_quote_age_uses_latest_applied_cts_and_freshness_windows(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.250,BTCUSDT,Buy,0.1,102,id-quote-age\n"
        )
        messages = [json.loads(line) for line in self._book_lines()]
        # Deliberately separate exchange ts from cts: freshness uses cts.
        messages[1]["ts"] = 1090
        messages[1]["cts"] = 1100
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )
        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(buy["quote_age_ms_sum"], 50)
        self.assertEqual(buy["quote_age_ms_max"], 50)
        self.assertEqual(buy["freshness"]["10"]["trades"], 0)
        self.assertEqual(buy["freshness"]["50"]["trades"], 1)
        self.assertEqual(buy["freshness"]["50"]["price_in_opposite_book"], 1)
        self.assertEqual(buy["freshness"]["50"]["price_at_best_opposite"], 1)
        self.assertEqual(buy["freshness"]["100"]["trades"], 1)

    def test_book_event_time_metrics_report_first_and_last_consumed_events(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.250,BTCUSDT,Buy,0.1,102,id-time-metrics\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)

        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")
        self.assertEqual(report["book"]["first_ts"], 1000)
        self.assertEqual(report["book"]["first_cts"], 1000)
        self.assertEqual(report["book"]["last_ts"], 1200)
        self.assertEqual(report["book"]["last_cts"], 1200)
        self.assertTrue(report["book"]["book_stream_fully_consumed"])


    def test_other_symbol_book_event_is_not_applied_to_btc_replay(self):
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [["100", "1"]], [["99", "50"]]),
            book_message("delta", 1200, 1200, 2, 12,
                         [["100", "1.5"]], [["101", "1"]]),
            book_message("snapshot", 1300, 1300, 3, 13,
                         [["100", "1.5"]], [["101", "1"]]),
        ]
        messages[1]["data"]["s"] = "ETHUSDT"
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.250,BTCUSDT,Buy,0.1,101,id-symbol-isolation\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )
        self.assertEqual(report["book"]["symbol_mismatches"], 1)
        self.assertEqual(report["book"]["delta_count"], 1)
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertEqual(report["book"]["snapshot_comparisons"][-1]["ask"]["size_mismatch_count"], 0)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_missing_symbol_book_event_is_not_applied_to_btc_replay(self):
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11,
                         [["100", "1"]], [["99", "50"]]),
            book_message("delta", 1200, 1200, 2, 12,
                         [["100", "1.5"]], [["101", "1"]]),
            book_message("snapshot", 1300, 1300, 3, 13,
                         [["100", "1.5"]], [["101", "1"]]),
        ]
        del messages[1]["data"]["s"]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.250,BTCUSDT,Buy,0.1,101,id-missing-symbol\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )
        self.assertEqual(report["book"]["missing_fields"], 1)
        self.assertEqual(report["book"]["delta_count"], 1)
        self.assertTrue(report["book"]["final_snapshot_matches"])
        self.assertEqual(report["book"]["snapshot_comparisons"][-1]["ask"]["size_mismatch_count"], 0)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_foreign_or_missing_symbol_event_cannot_contaminate_intermediate_trade_observation(self):
        for invalid_symbol in ("ETHUSDT", None):
            with self.subTest(invalid_symbol=invalid_symbol):
                messages = [
                    book_message("snapshot", 1000, 1000, 1, 10,
                                 [["100", "1"]], [["101", "1"]]),
                    book_message("delta", 1100, 1100, 2, 11,
                                 [["100", "1"]], [["99", "50"]]),
                    book_message("delta", 1200, 1200, 2, 12,
                                 [["100", "1.5"]], [["101", "1"]]),
                    book_message("snapshot", 1300, 1300, 3, 13,
                                 [["100", "1.5"]], [["101", "1"]]),
                ]
                if invalid_symbol is None:
                    del messages[1]["data"]["s"]
                else:
                    messages[1]["data"]["s"] = invalid_symbol

                # This trade occurs after the invalid 1.100s delta but before
                # the next valid BTCUSDT event. Applying the invalid ask at 99
                # would falsely count the trade price as present/in the book.
                trades = io.StringIO(
                    "timestamp,symbol,side,size,price,trdMatchID\n"
                    "1.150,BTCUSDT,Buy,0.1,99,id-intermediate-isolation\n"
                )
                report = match_trade_book_streams(
                    trades, [json.dumps(item) for item in messages], depth=1
                )

                self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
                buy = report["trade"]["by_side"]["Buy"]
                self.assertEqual(buy["price_in_opposite_book"], 0)
                self.assertEqual(buy["price_at_best_opposite"], 0)
                self.assertEqual(buy["price_at_or_beyond_best_opposite"], 0)
                self.assertEqual(report["book"]["delta_count"], 1)
                self.assertTrue(report["book"]["final_snapshot_matches"])
                self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_foreign_trade_symbol_cannot_contaminate_btc_trade_observations(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.080,ETHUSDT,Buy,0.1,101,foreign-1\n"
            "1.250,BTCUSDT,Buy,0.1,102,btc-1\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)

        self.assertEqual(report["trade"]["row_count"], 2)
        self.assertEqual(report["trade"]["symbol_mismatches"], 1)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(report["trade"]["first_timestamp"], "1.250")
        self.assertEqual(report["trade"]["last_timestamp"], "1.250")
        self.assertEqual(report["trade"]["timestamp_regressions"], 0)
        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(buy["trades"], 1)
        self.assertEqual(buy["price_in_opposite_book"], 1)
        self.assertEqual(buy["price_at_best_opposite"], 1)
        self.assertEqual(buy["price_at_or_beyond_best_opposite"], 1)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_interleaved_foreign_trade_cannot_change_btc_timestamp_bounds(self):
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,101,btc-1\n"
            "9.999,ETHUSDT,Sell,0.2,100,foreign-1\n"
            "1.250,BTCUSDT,Buy,0.1,102,btc-2\n"
        )
        report = match_trade_book_streams(trades, self._book_lines(), depth=1)

        self.assertEqual(report["trade"]["row_count"], 3)
        self.assertEqual(report["trade"]["symbol_mismatches"], 1)
        self.assertEqual(report["trade"]["first_timestamp"], "1.050")
        self.assertEqual(report["trade"]["last_timestamp"], "1.250")
        self.assertEqual(report["trade"]["timestamp_regressions"], 0)
        self.assertEqual(report["trade"]["by_side"]["Buy"]["trades"], 2)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_snapshot_gap_context_retention_is_bounded_and_metadata_only(self):
        # More gaps than the report cap must retain only the newest twenty
        # contexts, each with at most five events on either side.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]])
        ]
        current_u = 1
        current_seq = 10
        ts = 1000
        gap_ids = []
        for gap_index in range(22):
            current_u += 3
            current_seq += 3
            ts += 100
            gap_ids.append(current_u)
            messages.append(book_message(
                "snapshot", ts, ts, current_u, current_seq,
                [["100", "1"]], [["101", "1"]],
            ))
            for _ in range(5):
                current_u += 1
                current_seq += 1
                ts += 100
                messages.append(book_message(
                    "delta", ts, ts, current_u, current_seq, [], [],
                ))

        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )
        contexts = report["book"]["snapshot_update_id_gap_contexts"]

        self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 22)
        self.assertEqual(report["book"]["snapshot_update_ids_skipped"], 44)
        self.assertEqual(len(contexts), 20)
        self.assertEqual(
            [context["snapshot_event"]["update_id"] for context in contexts],
            gap_ids[-20:],
        )
        # Every retained context must keep its complete five-event evidence
        # window, not only the two retention-boundary contexts.
        for context in contexts:
            with self.subTest(gap=context["snapshot_event"]["update_id"]):
                gap_id = context["snapshot_event"]["update_id"]
                self.assertEqual(
                    [event["update_id"] for event in context["previous_events"]],
                    list(range(gap_id - 7, gap_id - 2)),
                )
                self.assertEqual(
                    [event["update_id"] for event in context["following_events"]],
                    list(range(gap_id + 1, gap_id + 6)),
                )
                window_events = (
                    context["previous_events"]
                    + [context["snapshot_event"]]
                    + context["following_events"]
                )
                window_update_ids = [event["update_id"] for event in window_events]
                self.assertEqual(window_update_ids, sorted(window_update_ids))
                self.assertEqual(len(window_update_ids), len(set(window_update_ids)))
                for event in window_events:
                    self.assertEqual(set(event), {
                        "type", "ts", "cts", "update_id", "sequence",
                        "update_id_delta", "sequence_delta", "cts_delta_ms",
                        "bid_update_count", "ask_update_count",
                    })
                    self.assertFalse({
                        "b", "a", "bids", "asks", "price", "size",
                    }.intersection(event))


    def test_overlapping_snapshot_gap_contexts_keep_independent_ordered_windows(self):
        # A second discontinuity inside the first context's following window
        # must be represented in both windows without cross-mutating either.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1100, 1100, 4, 13,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1200, 1200, 5, 14, [], []),
            book_message("snapshot", 1300, 1300, 8, 17,
                         [["100", "1"]], [["101", "1"]]),
        ]
        current_u = 8
        current_seq = 17
        ts = 1300
        for _ in range(5):
            current_u += 1
            current_seq += 1
            ts += 100
            messages.append(book_message(
                "delta", ts, ts, current_u, current_seq, [], [],
            ))

        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )
        contexts = report["book"]["snapshot_update_id_gap_contexts"]

        self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 2)
        self.assertEqual(report["book"]["snapshot_update_ids_skipped"], 4)
        self.assertEqual(
            [context["snapshot_event"]["update_id"] for context in contexts],
            [4, 8],
        )
        first, second = contexts
        first_following_ids = [event["update_id"] for event in first["following_events"]]
        second_previous_ids = [event["update_id"] for event in second["previous_events"]]
        self.assertEqual(first_following_ids, [5, 8, 9, 10, 11])
        self.assertIn(4, second_previous_ids)
        for context in contexts:
            window_ids = (
                [event["update_id"] for event in context["previous_events"]]
                + [context["snapshot_event"]["update_id"]]
                + [event["update_id"] for event in context["following_events"]]
            )
            self.assertEqual(window_ids, sorted(window_ids))
            self.assertEqual(len(window_ids), len(set(window_ids)))


    def test_three_overlapping_snapshot_gap_contexts_remain_independent(self):
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1100, 1100, 4, 13,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1200, 1200, 5, 14, [], []),
            book_message("snapshot", 1300, 1300, 8, 17,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1400, 1400, 9, 18, [], []),
            book_message("snapshot", 1500, 1500, 12, 21,
                         [["100", "1"]], [["101", "1"]]),
        ]
        for update_id in range(13, 18):
            ts = 1500 + (update_id - 12) * 100
            messages.append(book_message(
                "delta", ts, ts, update_id, update_id + 9, [], [],
            ))

        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )
        contexts = report["book"]["snapshot_update_id_gap_contexts"]

        self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 3)
        self.assertEqual(report["book"]["snapshot_update_ids_skipped"], 6)
        self.assertEqual(
            [context["snapshot_event"]["update_id"] for context in contexts],
            [4, 8, 12],
        )
        self.assertEqual(
            [event["update_id"] for event in contexts[0]["following_events"]],
            [5, 8, 9, 12, 13],
        )
        self.assertEqual(
            [event["update_id"] for event in contexts[1]["previous_events"]],
            [1, 4, 5],
        )
        self.assertEqual(
            [event["update_id"] for event in contexts[2]["previous_events"]],
            [1, 4, 5, 8, 9],
        )
        self.assertEqual(
            [
                [event["update_id"] for event in context["following_events"]]
                for context in contexts
            ],
            [
                [5, 8, 9, 12, 13],
                [9, 12, 13, 14, 15],
                [13, 14, 15, 16, 17],
            ],
        )
        for context in contexts:
            window_ids = (
                [event["update_id"] for event in context["previous_events"]]
                + [context["snapshot_event"]["update_id"]]
                + [event["update_id"] for event in context["following_events"]]
            )
            self.assertEqual(window_ids, sorted(window_ids))
            self.assertEqual(len(window_ids), len(set(window_ids)))

    def test_snapshot_gap_context_preserves_only_observed_partial_following_window(self):
        # If the stream ends before five later events arrive, retain only the
        # events actually observed; never pad a diagnostic window with guesses.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 2, 11, [], []),
            book_message("snapshot", 1200, 1200, 5, 14,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1300, 1300, 6, 15, [], []),
            book_message("delta", 1400, 1400, 7, 16, [], []),
        ]
        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )

        contexts = report["book"]["snapshot_update_id_gap_contexts"]
        self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 1)
        self.assertEqual(report["book"]["snapshot_update_ids_skipped"], 2)
        self.assertEqual(len(contexts), 1)
        context = contexts[0]
        self.assertEqual(context["snapshot_event"]["update_id"], 5)
        self.assertEqual(
            [event["update_id"] for event in context["previous_events"]],
            [1, 2],
        )
        self.assertEqual(
            [event["update_id"] for event in context["following_events"]],
            [6, 7],
        )
        self.assertEqual(len(context["following_events"]), 2)


    def test_snapshot_gap_context_preserves_partial_following_windows_of_zero_through_four_events(self):
        # Exercise every incomplete tail length, including a snapshot that is
        # the final stream event. Observed events are retained exactly; no
        # missing future events may be synthesized to fill a five-event window.
        for following_count in range(5):
            with self.subTest(following_count=following_count):
                messages = [
                    book_message("snapshot", 1000, 1000, 1, 10,
                                 [["100", "1"]], [["101", "1"]]),
                    book_message("delta", 1100, 1100, 2, 11, [], []),
                    book_message("snapshot", 1200, 1200, 5, 14,
                                 [["100", "1"]], [["101", "1"]]),
                ]
                for index in range(following_count):
                    update_id = 6 + index
                    timestamp = 1300 + index * 100
                    messages.append(
                        book_message("delta", timestamp, timestamp,
                                     update_id, 15 + index, [], [])
                    )

                report = match_trade_book_streams(
                    io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
                    [json.dumps(item) for item in messages],
                    depth=1,
                )
                contexts = report["book"]["snapshot_update_id_gap_contexts"]
                self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 1)
                self.assertEqual(report["book"]["snapshot_update_ids_skipped"], 2)
                self.assertEqual(len(contexts), 1)
                context = contexts[0]
                self.assertEqual(context["snapshot_event"]["update_id"], 5)
                self.assertEqual(
                    [event["update_id"] for event in context["previous_events"]],
                    [1, 2],
                )
                self.assertEqual(
                    [event["update_id"] for event in context["following_events"]],
                    list(range(6, 6 + following_count)),
                )
                self.assertEqual(len(context["following_events"]), following_count)

    def test_incomplete_snapshot_gap_windows_keep_exact_prior_metadata(self):
        # The stream-end boundary must not truncate preceding evidence or
        # leak book payload fields when the following window is incomplete.
        expected_metadata = {
            "type", "ts", "cts", "update_id", "sequence",
            "update_id_delta", "sequence_delta", "cts_delta_ms",
            "bid_update_count", "ask_update_count",
        }
        forbidden_payload = {"b", "a", "bids", "asks", "price", "size"}
        for following_count in range(5):
            with self.subTest(following_count=following_count):
                messages = [
                    book_message("snapshot", 1000, 1000, 1, 10,
                                 [["100", "1"]], [["101", "1"]]),
                    book_message("delta", 1100, 1100, 2, 11, [], []),
                    book_message("snapshot", 1200, 1200, 5, 14,
                                 [["100", "1"]], [["101", "1"]]),
                ]
                for index in range(following_count):
                    update_id = 6 + index
                    timestamp = 1300 + index * 100
                    messages.append(
                        book_message("delta", timestamp, timestamp,
                                     update_id, 15 + index, [], [])
                    )

                report = match_trade_book_streams(
                    io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
                    [json.dumps(item) for item in messages],
                    depth=1,
                )
                contexts = report["book"]["snapshot_update_id_gap_contexts"]
                self.assertEqual(len(contexts), 1)
                context = contexts[0]
                previous = context["previous_events"]
                following = context["following_events"]
                self.assertEqual(
                    [event["update_id"] for event in previous], [1, 2]
                )
                self.assertEqual(
                    [event["update_id"] for event in following],
                    list(range(6, 6 + following_count)),
                )
                all_events = previous + [context["snapshot_event"]] + following
                ids = [event["update_id"] for event in all_events]
                self.assertEqual(ids, sorted(ids))
                self.assertEqual(len(ids), len(set(ids)))
                for event in all_events:
                    self.assertEqual(set(event), expected_metadata)
                    self.assertFalse(forbidden_payload.intersection(event))


    def test_snapshot_gap_retention_keeps_partial_tail_without_padding(self):
        # Combine the twenty-context retention cap with an incomplete final
        # evidence window. The newest retained context must keep only observed
        # tail events, while earlier retained contexts remain complete.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]])
        ]
        current_u = 1
        current_seq = 10
        ts = 1000
        gap_ids = []
        for gap_index in range(22):
            current_u += 3
            current_seq += 3
            ts += 100
            gap_ids.append(current_u)
            messages.append(book_message(
                "snapshot", ts, ts, current_u, current_seq,
                [["100", "1"]], [["101", "1"]],
            ))
            delta_count = 2 if gap_index == 21 else 5
            for _ in range(delta_count):
                current_u += 1
                current_seq += 1
                ts += 100
                messages.append(book_message(
                    "delta", ts, ts, current_u, current_seq, [], [],
                ))

        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )
        contexts = report["book"]["snapshot_update_id_gap_contexts"]

        self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 22)
        self.assertEqual(report["book"]["snapshot_update_ids_skipped"], 44)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")
        self.assertEqual(len(contexts), 20)
        self.assertEqual(
            [context["snapshot_event"]["update_id"] for context in contexts],
            gap_ids[-20:],
        )

        expected_metadata = {
            "type", "ts", "cts", "update_id", "sequence",
            "update_id_delta", "sequence_delta", "cts_delta_ms",
            "bid_update_count", "ask_update_count",
        }
        forbidden_payload = {"b", "a", "bids", "asks", "price", "size"}
        for index, context in enumerate(contexts):
            gap_id = context["snapshot_event"]["update_id"]
            self.assertEqual(
                [event["update_id"] for event in context["previous_events"]],
                list(range(gap_id - 7, gap_id - 2)),
            )
            expected_following = (
                [gap_id + 1, gap_id + 2]
                if index == len(contexts) - 1
                else list(range(gap_id + 1, gap_id + 6))
            )
            following = context["following_events"]
            self.assertEqual(
                [event["update_id"] for event in following], expected_following
            )
            self.assertEqual(len(following), len(expected_following))

            all_events = (
                context["previous_events"] + [context["snapshot_event"]] + following
            )
            ids = [event["update_id"] for event in all_events]
            self.assertEqual(ids, sorted(ids))
            self.assertEqual(len(ids), len(set(ids)))
            for event in all_events:
                self.assertEqual(set(event), expected_metadata)
                self.assertFalse(forbidden_payload.intersection(event))


    def test_reset_snapshot_is_retained_as_following_evidence_not_a_new_gap(self):
        # A reset snapshot may occur inside the following window of a genuine
        # non-reset gap. Preserve it as observed evidence, but do not count it
        # as another gap or reset the earlier gap's aggregate counters.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11,
                         [], []),
            book_message("snapshot", 1200, 1200, 105, 15,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1300, 1300, 106, 16, [], []),
            book_message("snapshot", 1400, 1400, 1, 17,
                         [["99", "1"]], [["100", "1"]]),
            book_message("delta", 1500, 1500, 2, 18, [], []),
            book_message("snapshot", 1600, 1600, 3, 19,
                         [["99", "1"]], [["100", "1"]]),
        ]
        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )

        book = report["book"]
        contexts = book["snapshot_update_id_gap_contexts"]
        self.assertEqual(book["snapshot_update_id_gap_events"], 1)
        self.assertEqual(book["snapshot_update_ids_skipped"], 3)
        self.assertEqual(book["reset_snapshots"], 1)
        self.assertEqual(len(contexts), 1)
        self.assertEqual(contexts[0]["snapshot_event"]["update_id"], 105)
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[0]["following_events"]],
            [("delta", 106), ("snapshot", 1), ("delta", 2), ("snapshot", 3)],
        )
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_multiple_reset_snapshots_remain_in_later_gap_preceding_evidence(self):
        # Multiple epoch resets are real preceding events, not additional gaps.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11, [], []),
            book_message("snapshot", 1200, 1200, 1, 12,
                         [["99", "1"]], [["100", "1"]]),
            book_message("delta", 1300, 1300, 2, 13, [], []),
            book_message("snapshot", 1400, 1400, 1, 14,
                         [["98", "1"]], [["99", "1"]]),
            book_message("delta", 1500, 1500, 2, 15, [], []),
            book_message("snapshot", 1600, 1600, 5, 16,
                         [["98", "1"]], [["99", "1"]]),
            book_message("delta", 1700, 1700, 6, 17, [], []),
            book_message("delta", 1800, 1800, 7, 18, [], []),
            book_message("delta", 1900, 1900, 8, 19, [], []),
            book_message("delta", 2000, 2000, 9, 20, [], []),
            book_message("delta", 2100, 2100, 10, 21, [], []),
        ]
        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )

        book = report["book"]
        contexts = book["snapshot_update_id_gap_contexts"]
        self.assertEqual(book["reset_snapshots"], 2)
        self.assertEqual(book["snapshot_update_id_gap_events"], 1)
        self.assertEqual(book["snapshot_update_ids_skipped"], 2)
        self.assertEqual(len(contexts), 1)
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[0]["previous_events"]],
            [("delta", 101), ("snapshot", 1), ("delta", 2),
             ("snapshot", 1), ("delta", 2)],
        )
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[0]["following_events"]],
            [("delta", 6), ("delta", 7), ("delta", 8), ("delta", 9), ("delta", 10)],
        )
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_reset_snapshot_is_retained_in_preceding_evidence_for_later_gap(self):
        # The reset is a real chronological event in the preceding window of
        # a later non-reset gap. It must remain evidence without becoming a gap.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11, [], []),
            book_message("snapshot", 1200, 1200, 105, 15,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1300, 1300, 106, 16, [], []),
            book_message("snapshot", 1400, 1400, 1, 17,
                         [["99", "1"]], [["100", "1"]]),
            book_message("delta", 1500, 1500, 2, 18, [], []),
            book_message("snapshot", 1600, 1600, 5, 21,
                         [["99", "1"]], [["100", "1"]]),
            book_message("delta", 1700, 1700, 6, 22, [], []),
            book_message("delta", 1800, 1800, 7, 23, [], []),
            book_message("delta", 1900, 1900, 8, 24, [], []),
            book_message("delta", 2000, 2000, 9, 25, [], []),
            book_message("delta", 2100, 2100, 10, 26, [], []),
        ]
        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )

        book = report["book"]
        contexts = book["snapshot_update_id_gap_contexts"]
        self.assertEqual(book["snapshot_update_id_gap_events"], 2)
        self.assertEqual(book["snapshot_update_ids_skipped"], 5)
        self.assertEqual(book["reset_snapshots"], 1)
        self.assertEqual(len(contexts), 2)
        self.assertEqual(contexts[0]["snapshot_event"]["update_id"], 105)
        self.assertEqual(contexts[1]["snapshot_event"]["update_id"], 5)
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[1]["previous_events"]],
            [("delta", 101), ("snapshot", 105), ("delta", 106),
             ("snapshot", 1), ("delta", 2)],
        )
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[1]["following_events"]],
            [("delta", 6), ("delta", 7), ("delta", 8), ("delta", 9), ("delta", 10)],
        )
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")
    def test_multiple_reset_snapshots_remain_in_later_gap_following_evidence(self):
        # Multiple resets inside the following window remain observed evidence,
        # without creating extra gaps or padding the exact five-event window.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11, [], []),
            book_message("snapshot", 1200, 1200, 105, 15,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1300, 1300, 106, 16, [], []),
            book_message("snapshot", 1400, 1400, 1, 17,
                         [["99", "1"]], [["100", "1"]]),
            book_message("delta", 1500, 1500, 2, 18, [], []),
            book_message("snapshot", 1600, 1600, 1, 19,
                         [["98", "1"]], [["99", "1"]]),
            book_message("delta", 1700, 1700, 2, 20, [], []),
            book_message("delta", 1800, 1800, 3, 21, [], []),
        ]
        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )

        book = report["book"]
        contexts = book["snapshot_update_id_gap_contexts"]
        self.assertEqual(book["reset_snapshots"], 2)
        self.assertEqual(book["snapshot_update_id_gap_events"], 1)
        self.assertEqual(book["snapshot_update_ids_skipped"], 3)
        self.assertEqual(len(contexts), 1)
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[0]["following_events"]],
            [("delta", 106), ("snapshot", 1), ("delta", 2),
             ("snapshot", 1), ("delta", 2)],
        )
        self.assertEqual(len(contexts[0]["following_events"]), 5)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_overlapping_snapshot_gap_contexts_keep_independent_event_windows(self):
        # A second non-reset snapshot gap inside the first gap's following
        # window belongs to both observed windows, without cross-contamination.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1100, 1100, 103, 13,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1200, 1200, 106, 16,
                         [["100", "1"]], [["101", "1"]]),
        ]
        for update_id in range(107, 112):
            messages.append(book_message(
                "delta", 1200 + (update_id - 106) * 100,
                1200 + (update_id - 106) * 100,
                update_id, update_id + 10, [], [],
            ))

        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )
        book = report["book"]
        contexts = book["snapshot_update_id_gap_contexts"]

        self.assertEqual(book["snapshot_update_id_gap_events"], 2)
        self.assertEqual(book["snapshot_update_ids_skipped"], 4)
        self.assertEqual(book["reset_snapshots"], 0)
        self.assertEqual(len(contexts), 2)
        self.assertEqual(
            [event["update_id"] for event in contexts[0]["following_events"]],
            [106, 107, 108, 109, 110],
        )
        self.assertEqual(
            [event["update_id"] for event in contexts[1]["previous_events"]],
            [100, 103],
        )
        self.assertEqual(
            [event["update_id"] for event in contexts[1]["following_events"]],
            [107, 108, 109, 110, 111],
        )
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_reset_snapshot_remains_evidence_between_overlapping_gap_contexts(self):
        # The reset is chronological evidence in both overlapping windows,
        # but must not be counted as a third non-reset gap.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1100, 1100, 103, 13,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1200, 1200, 1, 17,
                         [["99", "1"]], [["100", "1"]]),
            book_message("snapshot", 1300, 1300, 4, 20,
                         [["99", "1"]], [["100", "1"]]),
        ]
        for update_id in range(5, 10):
            messages.append(book_message(
                "delta", 1300 + (update_id - 4) * 100,
                1300 + (update_id - 4) * 100,
                update_id, update_id + 10, [], [],
            ))

        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )
        book = report["book"]
        contexts = book["snapshot_update_id_gap_contexts"]

        self.assertEqual(book["snapshot_update_id_gap_events"], 2)
        self.assertEqual(book["snapshot_update_ids_skipped"], 4)
        self.assertEqual(book["reset_snapshots"], 1)
        self.assertEqual(len(contexts), 2)
        self.assertEqual(contexts[0]["snapshot_event"]["update_id"], 103)
        self.assertEqual(contexts[1]["snapshot_event"]["update_id"], 4)
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[0]["following_events"]],
            [("snapshot", 1), ("snapshot", 4), ("delta", 5),
             ("delta", 6), ("delta", 7)],
        )
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[1]["previous_events"]],
            [("snapshot", 100), ("snapshot", 103), ("snapshot", 1)],
        )
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[1]["following_events"]],
            [("delta", 5), ("delta", 6), ("delta", 7),
             ("delta", 8), ("delta", 9)],
        )
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_future_cts_is_not_applied_even_when_transport_ts_precedes_trade(self):
        # The delta's transport timestamp is earlier than the trade, but its
        # exchange event-time cts is later. It must not alter the preceding book.
        messages = [
            book_message("snapshot", 1000, 1000, 1, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1000, 1100, 3, 11,
                         [], [["101", "0"], ["102", "1"]]),
            book_message("snapshot", 1200, 1200, 4, 12,
                         [["100", "1"]], [["102", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.050,BTCUSDT,Buy,0.1,102,id-future-cts\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(buy["quote_age_ms_sum"], 50)
        self.assertEqual(buy["price_in_opposite_book"], 0)
        # The aggregate counter includes the future delta when the stream tail is consumed.
        # Trade-time exclusion is proved by the unchanged 50 ms quote and absent ask price.
        self.assertEqual(report["book"]["delta_price_updates"], 2)
        # The future delta is eventually consumed, but its skipped update ID
        # keeps the complete stream under review independently of trade timing.
        self.assertEqual(report["book"]["update_id_gap_events"], 1)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")




    def test_multiple_reset_epochs_keep_each_pre_replacement_trade_uncertain(self):
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11,
                         [["100", "2"]], [["101", "0"], ["102", "2"]]),
            # First reset: the trade before it has no proven preceding book.
            book_message("snapshot", 1200, 1200, 1, 12,
                         [["99", "3"]], [["100", "4"]]),
            book_message("delta", 1300, 1300, 2, 13,
                         [["99", "5"]], [["100", "0"], ["101", "6"]]),
            # A second reset starts another independent epoch.
            book_message("snapshot", 1400, 1400, 1, 14,
                         [["98", "7"]], [["99", "8"]]),
            book_message("delta", 1500, 1500, 2, 15,
                         [["98", "9"]], [["99", "0"], ["100", "10"]]),
            book_message("snapshot", 1600, 1600, 3, 16,
                         [["98", "9"]], [["100", "10"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.150,BTCUSDT,Buy,0.1,100,id-before-first-reset\n"
            "1.250,BTCUSDT,Buy,0.1,100,id-after-first-reset\n"
            "1.350,BTCUSDT,Buy,0.1,101,id-before-second-reset\n"
            "1.450,BTCUSDT,Buy,0.1,100,id-after-second-reset\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        self.assertEqual(report["book"]["reset_snapshots"], 2)
        self.assertEqual(report["book"]["snapshot_replacement_count"], 3)
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 2)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 2)
        self.assertEqual(report["trade"]["by_side"]["Buy"]["trades"], 2)
        self.assertEqual(report["book"]["snapshot_update_id_gap_events"], 0)
        self.assertTrue(report["book"]["all_snapshot_comparisons_match"])
        self.assertTrue(report["trade_checks_passed"])
        self.assertFalse(report["book_checks_passed"])
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")



    def test_trade_at_reset_snapshot_cts_uses_replacement_book(self):
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11,
                         [], [["101", "0"], ["102", "1"]]),
            # The reset snapshot is applied before a trade at the exact same cts.
            book_message("snapshot", 1200, 1200, 1, 12,
                         [["99", "1"]], [["100", "1"]]),
            book_message("delta", 1300, 1300, 2, 13,
                         [], [["100", "0"], ["101", "1"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.199,BTCUSDT,Buy,0.1,100,id-before-reset-cts\n"
            "1.200,BTCUSDT,Buy,0.1,100,id-at-reset-cts\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(report["book"]["reset_snapshots"], 1)
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 1)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        # Only the trade at cts=1200 is matched, against the reset snapshot's ask.
        self.assertEqual(buy["trades"], 1)
        self.assertEqual(buy["price_in_opposite_book"], 1)
        self.assertEqual(buy["quote_age_ms_sum"], 0)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_exact_cts_trades_at_multiple_reset_epochs_use_each_replacement_book(self):
        # Both reset boundaries must be inclusive for the replacement snapshot.
        # Trades immediately before each reset remain uncertain independently.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11,
                         [["100", "2"]], [["101", "0"], ["102", "2"]]),
            book_message("snapshot", 1200, 1200, 1, 12,
                         [["99", "3"]], [["100", "4"]]),
            book_message("delta", 1300, 1300, 2, 13,
                         [["99", "5"]], [["100", "0"], ["101", "6"]]),
            book_message("snapshot", 1400, 1400, 1, 14,
                         [["98", "7"]], [["99", "8"]]),
            book_message("delta", 1500, 1500, 2, 15,
                         [["98", "9"]], [["99", "0"], ["100", "10"]]),
            book_message("snapshot", 1600, 1600, 3, 16,
                         [["98", "9"]], [["100", "10"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.199,BTCUSDT,Buy,0.1,100,id-before-first-reset\n"
            "1.200,BTCUSDT,Buy,0.1,100,id-at-first-reset\n"
            "1.399,BTCUSDT,Buy,0.1,101,id-before-second-reset\n"
            "1.400,BTCUSDT,Buy,0.1,99,id-at-second-reset\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(report["book"]["reset_snapshots"], 2)
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 2)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 2)
        self.assertEqual(buy["trades"], 2)
        self.assertEqual(buy["price_in_opposite_book"], 2)
        self.assertEqual(buy["quote_age_ms_sum"], 0)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_sell_exact_cts_trades_at_multiple_reset_epochs_use_each_replacement_book(self):
        # SELL trades immediately before resets stay uncertain; exact-boundary
        # SELL trades use each replacement epoch's bid.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1100, 1100, 101, 11,
                         [["100", "2"]], [["101", "0"], ["102", "2"]]),
            book_message("snapshot", 1200, 1200, 1, 12,
                         [["99", "3"]], [["100", "4"]]),
            book_message("delta", 1300, 1300, 2, 13,
                         [["99", "5"]], [["100", "0"], ["101", "6"]]),
            book_message("snapshot", 1400, 1400, 1, 14,
                         [["98", "7"]], [["99", "8"]]),
            book_message("delta", 1500, 1500, 2, 15,
                         [["98", "9"]], [["99", "0"], ["100", "10"]]),
            book_message("snapshot", 1600, 1600, 3, 16,
                         [["98", "9"]], [["100", "10"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.199,BTCUSDT,Sell,0.1,100,id-sell-before-first-reset\n"
            "1.200,BTCUSDT,Sell,0.1,99,id-sell-at-first-reset\n"
            "1.399,BTCUSDT,Sell,0.1,99,id-sell-before-second-reset\n"
            "1.400,BTCUSDT,Sell,0.1,98,id-sell-at-second-reset\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        sell = report["trade"]["by_side"]["Sell"]
        self.assertEqual(report["book"]["reset_snapshots"], 2)
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 2)
        self.assertEqual(sell["trades"], 2)
        self.assertEqual(sell["price_in_opposite_book"], 2)
        self.assertEqual(sell["quote_age_ms_sum"], 0)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_sell_trades_at_multiple_reset_cts_use_replacement_books_before_transport_ts(self):
        # Both replacement epochs are effective by cts while their transport ts is later.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 2100, 1100, 101, 11,
                         [["100", "0"], ["99", "1"]], []),
            book_message("snapshot", 2200, 1200, 1, 12,
                         [["99", "3"]], [["100", "4"]]),
            book_message("delta", 2300, 1300, 2, 13,
                         [["99", "5"]], [["100", "0"], ["101", "6"]]),
            book_message("snapshot", 2400, 1400, 1, 14,
                         [["98", "7"]], [["99", "8"]]),
            book_message("delta", 2500, 1500, 2, 15,
                         [["98", "9"]], [["99", "0"], ["100", "10"]]),
            book_message("snapshot", 2600, 1600, 3, 16,
                         [["98", "9"]], [["100", "10"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.199,BTCUSDT,Sell,0.1,100,id-sell-before-first-reset\n"
            "1.200,BTCUSDT,Sell,0.1,99,id-sell-at-first-reset\n"
            "1.399,BTCUSDT,Sell,0.1,99,id-sell-before-second-reset\n"
            "1.400,BTCUSDT,Sell,0.1,98,id-sell-at-second-reset\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        sell = report["trade"]["by_side"]["Sell"]
        self.assertEqual(report["book"]["reset_snapshots"], 2)
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 2)
        # Only the two exact-boundary trades have a proven preceding replacement book.
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 2)
        self.assertEqual(sell["trades"], 2)
        self.assertEqual(sell["price_in_opposite_book"], 2)
        self.assertEqual(sell["quote_age_ms_sum"], 0)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_buy_trades_at_multiple_reset_cts_use_replacement_books_before_transport_ts(self):
        # BUY mirrors the SELL multi-reset case: replacement asks are effective
        # by exchange cts even though their transport timestamps are later.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 2100, 1100, 101, 11,
                         [["100", "0"], ["99", "1"]], []),
            book_message("snapshot", 2200, 1200, 1, 12,
                         [["99", "3"]], [["100", "4"]]),
            book_message("delta", 2300, 1300, 2, 13,
                         [["99", "5"]], [["100", "0"], ["101", "6"]]),
            book_message("snapshot", 2400, 1400, 1, 14,
                         [["98", "7"]], [["99", "8"]]),
            book_message("delta", 2500, 1500, 2, 15,
                         [["98", "9"]], [["99", "0"], ["100", "10"]]),
            book_message("snapshot", 2600, 1600, 3, 16,
                         [["98", "9"]], [["100", "10"]]),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.199,BTCUSDT,Buy,0.1,100,id-buy-before-first-reset\n"
            "1.200,BTCUSDT,Buy,0.1,100,id-buy-at-first-reset\n"
            "1.399,BTCUSDT,Buy,0.1,101,id-buy-before-second-reset\n"
            "1.400,BTCUSDT,Buy,0.1,99,id-buy-at-second-reset\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        buy = report["trade"]["by_side"]["Buy"]
        self.assertEqual(report["book"]["reset_snapshots"], 2)
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 2)
        # Only the two exact-boundary trades have a proven preceding replacement book.
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 2)
        self.assertEqual(buy["trades"], 2)
        self.assertEqual(buy["price_in_opposite_book"], 2)
        self.assertEqual(buy["quote_age_ms_sum"], 0)
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")

    def test_sell_trade_uses_cts_not_future_transport_ts(self):
        # A future transport ts must not delay a delta already effective at cts.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("delta", 1300, 1100, 101, 11,
                         [["100", "0"], ["99", "1"]], []),
            book_message("snapshot", 1400, 1200, 102, 12,
                         [["99", "1"]], [["101", "1"]]),
            book_message("delta", 1500, 1300, 103, 13, [], []),
        ]
        trades = io.StringIO(
            "timestamp,symbol,side,size,price,trdMatchID\n"
            "1.250,BTCUSDT,Sell,0.1,99,id-sell-cts-before-transport-ts\n"
        )
        report = match_trade_book_streams(
            trades, [json.dumps(item) for item in messages], depth=1
        )

        sell = report["trade"]["by_side"]["Sell"]
        self.assertEqual(report["trade"]["trades_before_snapshot_replacement"], 0)
        self.assertEqual(report["trade"]["trades_with_preceding_book"], 1)
        self.assertEqual(sell["trades"], 1)
        self.assertEqual(sell["price_in_opposite_book"], 1)
        self.assertEqual(sell["quote_age_ms_sum"], 50)
        self.assertTrue(report["book"]["snapshot_comparisons"][0]["matches"])
        self.assertEqual(report["overall_status"], "TRADE_BOOK_MATCH_AUDIT_OK")


if __name__ == "__main__":
    unittest.main()
