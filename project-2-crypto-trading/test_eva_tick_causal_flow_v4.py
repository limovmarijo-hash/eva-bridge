import unittest
from decimal import Decimal
from eva_tick_causal_flow_v4 import Trade, CausalTradeTape, parse_aggtrade_row, timestamp_to_us

class CausalV4Tests(unittest.TestCase):
    def tape(self):
        return CausalTradeTape([
            Trade(1, 100, Decimal('100'), Decimal('1'), False),
            Trade(2, 200, Decimal('101'), Decimal('1'), True),
            Trade(3, 200, Decimal('102'), Decimal('2'), False),
            Trade(4, 300, Decimal('103'), Decimal('1'), False),
        ], symbol='BTCUSDT', venue='BINANCE_SPOT', timestamp_unit='us')

    def test_equal_cutoff_bucket_excluded(self):
        r = self.tape().signed_quote_flow_before(300, 250, latency_us=100)
        self.assertEqual(r['trade_count'], 1)
        self.assertEqual(r['last_included_ts_us'], 100)
        self.assertEqual(r['exclusive_cutoff_ts_us'], 200)

    def test_latency_moves_cutoff_back(self):
        r = self.tape().signed_quote_flow_before(400, 500, latency_us=100)
        self.assertEqual(r['trade_count'], 3)
        self.assertEqual(r['last_included_ts_us'], 200)

    def test_explicit_ms_unit(self):
        self.assertEqual(timestamp_to_us('1760000000000', 'ms'), 1760000000000000)

    def test_explicit_us_unit(self):
        self.assertEqual(timestamp_to_us('1760000000000000', 'us'), 1760000000000000)

    def test_missing_unit_rejected(self):
        with self.assertRaises(ValueError): timestamp_to_us('1760000000000', '')

    def test_malformed_flag_rejected(self):
        with self.assertRaises(ValueError): parse_aggtrade_row(['1','100','1','1','1','1760000000000','yes'], timestamp_unit='ms')

    def test_invalid_decimal_rejected(self):
        with self.assertRaises(ValueError): parse_aggtrade_row(['1','NaN','1','1','1','1760000000000','false'], timestamp_unit='ms')

    def test_nonchronological_rejected(self):
        with self.assertRaises(ValueError): CausalTradeTape([Trade(2,200,Decimal(1),Decimal(1),False), Trade(3,100,Decimal(1),Decimal(1),False)], symbol='BTCUSDT', venue='BINANCE_SPOT', timestamp_unit='us')

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError): CausalTradeTape([Trade(2,100,Decimal(1),Decimal(1),False), Trade(2,200,Decimal(1),Decimal(1),False)], symbol='BTCUSDT', venue='BINANCE_SPOT', timestamp_unit='us')

    def test_invalid_latency_rejected(self):
        with self.assertRaises(ValueError): self.tape().signed_quote_flow_before(300, 100, latency_us=-1)

if __name__ == '__main__': unittest.main()
