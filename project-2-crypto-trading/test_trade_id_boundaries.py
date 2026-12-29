import unittest

from validate_raw_trade_id_boundaries import validate_raw_trade_id_boundaries


DAYS = ("2026-12-01", "2026-12-02", "2026-12-03")


def reports(first=(10, 20, 30), last=(19, 29, 39)):
    return [
        {
            "symbol": "BTCUSDT",
            "date_utc": day,
            "first_trade_id": start,
            "last_trade_id": end,
        }
        for day, start, end in zip(DAYS, first, last)
    ]


class TradeIdBoundaryTests(unittest.TestCase):
    def test_accepts_contiguous_adjacent_day_boundaries(self):
        result = validate_raw_trade_id_boundaries(
            reports(), ("BTCUSDT",), DAYS
        )
        self.assertEqual(
            result,
            {
                "BTCUSDT": {
                    "adjacent_day_boundaries_checked": 2,
                    "continuous": True,
                }
            },
        )

    def test_allows_gaps_inside_each_archive(self):
        result = validate_raw_trade_id_boundaries(
            reports(first=(10, 20, 50), last=(19, 49, 79)),
            ("BTCUSDT",),
            DAYS,
        )
        self.assertTrue(result["BTCUSDT"]["continuous"])

    def test_rejects_missing_report(self):
        with self.assertRaisesRegex(ValueError, "Expected 3 reports"):
            validate_raw_trade_id_boundaries(
                reports()[:-1], ("BTCUSDT",), DAYS
            )

    def test_rejects_duplicate_day_replacing_missing_day(self):
        rows = reports()
        rows[1]["date_utc"] = DAYS[0]
        with self.assertRaisesRegex(ValueError, "one report for each UTC day"):
            validate_raw_trade_id_boundaries(rows, ("BTCUSDT",), DAYS)

    def test_rejects_unexpected_day(self):
        rows = reports()
        rows[2]["date_utc"] = "2026-12-04"
        with self.assertRaisesRegex(ValueError, "one report for each UTC day"):
            validate_raw_trade_id_boundaries(rows, ("BTCUSDT",), DAYS)

    def test_rejects_duplicate_expected_days(self):
        with self.assertRaisesRegex(ValueError, "Expected UTC days must be unique"):
            validate_raw_trade_id_boundaries(
                reports(), ("BTCUSDT",), (DAYS[0], DAYS[0], DAYS[2])
            )

    def test_rejects_missing_boundary_id(self):
        rows = reports()
        rows[1]["first_trade_id"] = None
        with self.assertRaisesRegex(ValueError, "Missing or invalid"):
            validate_raw_trade_id_boundaries(rows, ("BTCUSDT",), DAYS)

    def test_rejects_non_integer_boundary_id(self):
        rows = reports()
        rows[1]["first_trade_id"] = "20"
        with self.assertRaisesRegex(ValueError, "Missing or invalid"):
            validate_raw_trade_id_boundaries(rows, ("BTCUSDT",), DAYS)

    def test_rejects_boolean_boundary_id(self):
        rows = reports()
        rows[1]["first_trade_id"] = True
        with self.assertRaisesRegex(ValueError, "Missing or invalid"):
            validate_raw_trade_id_boundaries(rows, ("BTCUSDT",), DAYS)

    def test_rejects_interrupted_boundary(self):
        rows = reports(first=(10, 21, 30))
        with self.assertRaisesRegex(ValueError, "discontinuity"):
            validate_raw_trade_id_boundaries(rows, ("BTCUSDT",), DAYS)

    def test_rejects_duplicate_boundary_id(self):
        rows = reports(first=(10, 19, 30))
        with self.assertRaisesRegex(ValueError, "discontinuity"):
            validate_raw_trade_id_boundaries(rows, ("BTCUSDT",), DAYS)


if __name__ == "__main__":
    unittest.main()
