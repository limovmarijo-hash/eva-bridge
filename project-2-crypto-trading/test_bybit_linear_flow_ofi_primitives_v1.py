import unittest
from decimal import Decimal
from eva_bybit_decimal_book_v1 import DecimalBookLevel, DecimalBookSnapshot
from bybit_linear_flow_ofi_primitives_v1 import aggregate_full_depth_ofi, aggregate_signed_aggressive_notional, full_depth_displayed_notional, full_depth_ofi_event

DAY_START = Decimal("1798243200")

def make_book(*, bid_top_size="1", ask_top_size="1", cts_ms=1798243200000, depth=200):
    bids = tuple(DecimalBookLevel(Decimal(200-i), Decimal(bid_top_size) if i == 0 else Decimal(1)) for i in range(depth))
    asks = tuple(DecimalBookLevel(Decimal(201+i), Decimal(ask_top_size) if i == 0 else Decimal(1)) for i in range(depth))
    return DecimalBookSnapshot("BTCUSDT", 200, cts_ms, cts_ms, 1, 1, bids, asks)

class SignedFlowTests(unittest.TestCase):
    def test_exact_decimal_rpi_exclusion_and_minute_buckets(self):
        rows = [
            {"symbol":"BTCUSDT","timestamp":DAY_START+Decimal("0.1234"),"side":"Buy","price":Decimal("10.25"),"size":Decimal("2"),"RPI":"0"},
            {"symbol":"BTCUSDT","timestamp":DAY_START+Decimal("59.9999"),"side":"Sell","price":Decimal("5"),"size":Decimal("1"),"RPI":"0"},
            {"symbol":"BTCUSDT","timestamp":DAY_START+Decimal("30"),"side":"Buy","price":Decimal("999"),"size":Decimal("9"),"RPI":"1"},
            {"symbol":"BTCUSDT","timestamp":DAY_START+Decimal("60"),"side":"Sell","price":Decimal("3"),"size":Decimal("2"),"RPI":"0"},
        ]
        got=aggregate_signed_aggressive_notional(rows,symbol="BTCUSDT",date_utc="2026-12-26")
        first=got[1798243200000]
        self.assertEqual(first["signed_quote_notional"],"15.50")
        self.assertEqual(first["buy_quote_notional"],"20.50")
        self.assertEqual(first["sell_quote_notional"],"5")
        self.assertEqual(first["rpi_records"],1)
        self.assertEqual(first["non_rpi_records"],2)
        self.assertEqual(got[1798243260000]["signed_quote_notional"],"-6")

    def test_rejects_float_timestamp_and_out_of_day_rows(self):
        base={"symbol":"BTCUSDT","side":"Buy","price":Decimal(1),"size":Decimal(1),"RPI":"0"}
        with self.assertRaisesRegex(ValueError,"timestamp_must_be_decimal"):
            aggregate_signed_aggressive_notional([{**base,"timestamp":1798243200.5}],symbol="BTCUSDT",date_utc="2026-12-26")
        with self.assertRaisesRegex(ValueError,"outside_utc_day"):
            aggregate_signed_aggressive_notional([{**base,"timestamp":DAY_START+Decimal(86400)}],symbol="BTCUSDT",date_utc="2026-12-26")

class FullDepthOfiTests(unittest.TestCase):
    def test_full_depth_notional_and_event_ofi(self):
        before,after=make_book(),make_book(bid_top_size="2")
        bid,ask=full_depth_displayed_notional(before)
        self.assertEqual(bid,sum((Decimal(200-i) for i in range(200)),Decimal(0)))
        self.assertEqual(ask,sum((Decimal(201+i) for i in range(200)),Decimal(0)))
        self.assertEqual(full_depth_ofi_event(before,after),Decimal(200))

    def test_incomplete_depth_rejected(self):
        with self.assertRaisesRegex(ValueError,"complete_200_level"):
            full_depth_displayed_notional(make_book(depth=199))

    def test_snapshot_reset_invalidates_minute(self):
        before,after=make_book(),make_book(bid_top_size="2",cts_ms=1798243200100)
        got=aggregate_full_depth_ofi([(1798243200000,"delta",before,after),(1798243200000,"snapshot",after,after)])
        self.assertIsNone(got[1798243200000]["normalized_ofi"])
        self.assertEqual(got[1798243200000]["invalid_reason"],"snapshot_reset_inside_minute")

    def test_normalization_uses_starting_notional(self):
        before,after=make_book(),make_book(bid_top_size="2",cts_ms=1798243200100)
        got=aggregate_full_depth_ofi([(1798243200000,"delta",before,after)])
        # Match the production primitive's explicit 50-digit Decimal context.
        from decimal import localcontext
        with localcontext() as context:
            context.prec = 50
            expected = Decimal(200) / sum(full_depth_displayed_notional(before))
        self.assertEqual(Decimal(got[1798243200000]["normalized_ofi"]), expected)

    def test_multiple_deltas_in_same_minute_are_accumulated(self):
        before = make_book()
        middle = make_book(bid_top_size="2", cts_ms=1798243200100)
        after = make_book(bid_top_size="3", cts_ms=1798243200200)
        got = aggregate_full_depth_ofi([
            (1798243200000, "delta", before, middle),
            (1798243200000, "delta", middle, after),
        ])
        self.assertEqual(got[1798243200000]["ofi_numerator"], "400")
        self.assertEqual(got[1798243200000]["event_count"], 2)
        self.assertIsNone(got[1798243200000]["invalid_reason"])

if __name__=="__main__":
    unittest.main()
