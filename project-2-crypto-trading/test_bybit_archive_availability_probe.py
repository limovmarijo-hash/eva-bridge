import unittest
from unittest.mock import patch

from bybit_archive_availability_probe import (
    build_archive_urls,
    run_probe,
    validate_date,
    validate_symbol,
)


class BybitArchiveProbeTests(unittest.TestCase):
    def test_builds_public_trade_and_linear_ob200_urls(self):
        targets = build_archive_urls("BTCUSDT", "2026-12-20")
        self.assertEqual(len(targets), 2)
        self.assertEqual(
            targets[0]["url"],
            "https://public.bybit.com/trading/BTCUSDT/BTCUSDT2026-12-20.csv.gz",
        )
        self.assertEqual(
            targets[1]["url"],
            "https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/"
            "2026-12-20_BTCUSDT_ob200.data.zip",
        )

    def test_rejects_invalid_date_and_noncanonical_date(self):
        for value in ("2026-2-01", "2026-02-30", "../2026-12-20", ""):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_date(value)

    def test_rejects_invalid_symbol(self):
        for value in ("btcUsdt", "BTC/USDT", "../BTCUSDT", "", "BTC USDT"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "invalid_symbol"):
                    validate_symbol(value)

    @patch("bybit_archive_availability_probe.probe_url")
    def test_report_distinguishes_partial_availability_without_downloading(self, probe):
        probe.side_effect = [
            {"available": True, "http_status": 200, "size_bytes": 100,
             "probe_method": "head", "last_modified": None,
             "range_honored": None, "error": None},
            {"available": False, "http_status": 404, "size_bytes": None,
             "probe_method": "head", "last_modified": None,
             "range_honored": None, "error": "http_404"},
        ]
        report = run_probe("2026-12-20", ["BTCUSDT"])
        self.assertEqual(report["overall_status"], "PARTIAL")
        self.assertEqual(report["available_count"], 1)
        self.assertEqual(report["target_count"], 2)
        self.assertEqual(report["downloaded_archive_bytes"], 0)
        self.assertEqual(probe.call_count, 2)

    def test_rejects_empty_symbol_list_and_out_of_range_timeout(self):
        with self.assertRaisesRegex(ValueError, "nonempty_list"):
            run_probe("2026-12-20", [])
        with self.assertRaisesRegex(ValueError, "timeout_out_of_range"):
            run_probe("2026-12-20", ["BTCUSDT"], 121)


if __name__ == "__main__":
    unittest.main()
