import csv
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
import datetime as dt
from pathlib import Path
from decimal import Decimal

from reconcile_aggtrades_1m_kline import (
    add_aggtrade_row,
    compare_minute_maps,
    minute_open_ms,
    mismatch_ranges,
    reconcile_day,
)


def write_zip(path: Path, member_name: str, csv_text: str):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(member_name, csv_text)


def write_sidecar(path: Path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    Path(str(path) + ".CHECKSUM").write_text(f"{digest}  {path.name}\n", encoding="utf-8")


def synthetic_fixture(root: Path, kline_dir: Path, kline_volume: str):
    day = "2026-12-20"
    start_ms = int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    agg_path = root / f"BTCUSDT-aggTrades-{day}.zip"
    agg_buf = io.StringIO()
    writer = csv.writer(agg_buf, lineterminator="\n")
    writer.writerow(["agg_trade_id", "price", "quantity", "first_trade_id", "last_trade_id", "transact_time", "is_buyer_maker"])
    writer.writerow(["1", "1", "1", "1", "1", str(start_ms + 1000), "false"])
    write_zip(agg_path, f"BTCUSDT-aggTrades-{day}.csv", agg_buf.getvalue())
    write_sidecar(agg_path)

    kline_path = kline_dir / f"BTCUSDT-1m-{day}.zip"
    kline_buf = io.StringIO()
    writer = csv.writer(kline_buf, lineterminator="\n")
    writer.writerow(["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "count", "taker_buy_volume", "taker_buy_quote_volume", "ignore"])
    for minute in range(1440):
        open_ms = start_ms + minute * 60_000
        volume = kline_volume if minute == 0 else "0"
        quote = kline_volume if minute == 0 else "0"
        taker = kline_volume if minute == 0 else "0"
        writer.writerow([str(open_ms), "1", "1", "1", "1", volume, str(open_ms + 59_999), quote, "1" if minute == 0 else "0", taker, taker, "0"])
    write_zip(kline_path, f"BTCUSDT-1m-{day}.csv", kline_buf.getvalue())
    write_sidecar(kline_path)

    delta = str(Decimal(kline_volume) - Decimal("1"))
    report = {
        "results": [{
            "symbol": "BTCUSDT",
            "base_volume_difference": delta,
            "quote_volume_difference": delta,
            "taker_buy_base_difference": delta,
            "taker_buy_quote_difference": delta,
        }]
    }
    (root / f"kline_reconciliation_{day}.json").write_text(json.dumps(report), encoding="utf-8")


class PerMinuteReconciliationTests(unittest.TestCase):
    def test_minute_bucket_floor(self):
        self.assertEqual(minute_open_ms(0), 0)
        self.assertEqual(minute_open_ms(59_999), 0)
        self.assertEqual(minute_open_ms(60_000), 60_000)
        self.assertEqual(minute_open_ms(86_399_999), 86_340_000)

    def test_aggtrade_buyer_maker_mapping(self):
        totals = {}
        start, end = 0, 86_400_000
        add_aggtrade_row(totals, ["1", "100", "2", "1", "1", "1", "false"], start, end)
        add_aggtrade_row(totals, ["2", "101", "3", "2", "2", "2", "true"], start, end)
        bucket = totals[0]
        self.assertEqual(bucket["base_volume"], Decimal("5"))
        self.assertEqual(bucket["quote_volume"], Decimal("503"))
        self.assertEqual(bucket["taker_buy_base"], Decimal("2"))
        self.assertEqual(bucket["taker_buy_quote"], Decimal("200"))

    def test_daily_delta_is_sum_of_minute_deltas(self):
        agg = {
            0: {"base_volume": Decimal("1"), "quote_volume": Decimal("100"),
                "taker_buy_base": Decimal("0.4"), "taker_buy_quote": Decimal("40")},
            60_000: {"base_volume": Decimal("2"), "quote_volume": Decimal("200"),
                     "taker_buy_base": Decimal("1"), "taker_buy_quote": Decimal("100")},
        }
        kline = {
            0: {"base_volume": Decimal("1.2"), "quote_volume": Decimal("120"),
                "taker_buy_base": Decimal("0.3"), "taker_buy_quote": Decimal("30")},
            60_000: {"base_volume": Decimal("1.8"), "quote_volume": Decimal("180"),
                     "taker_buy_base": Decimal("1.1"), "taker_buy_quote": Decimal("110")},
        }
        mismatches, sums = compare_minute_maps(agg, kline, [0, 60_000])
        self.assertEqual(len(mismatches), 2)
        self.assertEqual(sums["base_volume"], Decimal("0.0"))
        self.assertEqual(sums["quote_volume"], Decimal("0"))
        self.assertEqual(sums["taker_buy_base"], Decimal("0.0"))
        self.assertEqual(sums["taker_buy_quote"], Decimal("0"))

    def test_missing_agg_minute_is_zero_filled(self):
        kline = {0: {"base_volume": Decimal("1"), "quote_volume": Decimal("100"),
                     "taker_buy_base": Decimal("0.5"), "taker_buy_quote": Decimal("50")}}
        mismatches, sums = compare_minute_maps({}, kline, [0])
        self.assertEqual(len(mismatches), 1)
        self.assertEqual(sums["base_volume"], Decimal("1"))
        self.assertEqual(sums["taker_buy_base"], Decimal("0.5"))

    def test_mismatch_ranges_group_adjacent_minutes(self):
        items = [
            {"minute_open_time_ms": 0, "base_volume": Decimal("1"), "quote_volume": Decimal("10"),
             "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0")},
            {"minute_open_time_ms": 60_000, "base_volume": Decimal("-1"), "quote_volume": Decimal("-10"),
             "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0")},
            {"minute_open_time_ms": 180_000, "base_volume": Decimal("2"), "quote_volume": Decimal("20"),
             "taker_buy_base": Decimal("0"), "taker_buy_quote": Decimal("0")},
        ]
        ranges = mismatch_ranges(items)
        self.assertEqual(len(ranges), 2)
        self.assertEqual(ranges[0]["minute_count"], 2)
        self.assertEqual(ranges[0]["base_volume"], Decimal("0"))
        self.assertEqual(ranges[1]["minute_count"], 1)

    def test_invalid_is_buyer_maker_rejected(self):
        with self.assertRaises(ValueError):
            add_aggtrade_row({}, ["1", "100", "1", "1", "1", "1", "maybe"], 0, 86_400_000)

    def test_end_to_end_exact_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kline_dir = root / "klines_1m"
            kline_dir.mkdir()
            synthetic_fixture(root, kline_dir, "1")
            result = reconcile_day(root, kline_dir, "BTCUSDT", "2026-12-20")
            self.assertEqual(result["status"], "PER_MINUTE_MATCH")
            self.assertEqual(result["mismatch_minute_count"], 0)
            self.assertTrue(all(result["per_minute_sums_match_daily_report"].values()))

    def test_end_to_end_daily_delta_localized(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kline_dir = root / "klines_1m"
            kline_dir.mkdir()
            synthetic_fixture(root, kline_dir, "2")
            result = reconcile_day(root, kline_dir, "BTCUSDT", "2026-12-20")
            self.assertEqual(result["status"], "DAILY_DELTA_LOCALIZED")
            self.assertEqual(result["mismatch_minute_count"], 1)
            self.assertTrue(all(result["per_minute_sums_match_daily_report"].values()))

    def test_retry_report_directory_selects_archive_copy(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kline_dir = root / "klines_1m"
            kline_dir.mkdir()
            synthetic_fixture(root, kline_dir, "1")
            retry_dir = root / "2026-12-20-retry" / "aggTrades"
            retry_dir.mkdir(parents=True)
            archive = root / "BTCUSDT-aggTrades-2026-12-20.zip"
            sidecar = Path(str(archive) + ".CHECKSUM")
            shutil.copy2(archive, retry_dir / archive.name)
            shutil.copy2(sidecar, Path(str(retry_dir / archive.name) + ".CHECKSUM"))
            report = root / "kline_reconciliation_2026-12-20.json"
            shutil.move(str(report), str(retry_dir / report.name))
            result = reconcile_day(root, kline_dir, "BTCUSDT", "2026-12-20")
            self.assertEqual(result["status"], "PER_MINUTE_MATCH")
            self.assertEqual(Path(result["aggtrades"]["path"]).parent, retry_dir)


if __name__ == "__main__":
    unittest.main()
