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


if __name__ == "__main__":
    unittest.main()
