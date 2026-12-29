import unittest
from types import SimpleNamespace

from audit_aggtrade_crossday_coverage import match_samples_to_aggregate_ranges


class CrossDayCoverageTests(unittest.TestCase):
    def test_matches_only_ids_inside_previous_day_ranges(self):
        samples = [
            {"bucket": "before", "trade_id": 101},
            {"bucket": "before", "trade_id": 102},
            {"bucket": "before", "trade_id": 150},
            {"bucket": "before", "trade_id": 201},
        ]
        rows = [
            SimpleNamespace(agg_id=8, first_trade_id=90, last_trade_id=102,
                            timestamp_us=123000000, price="10", quantity="2",
                            buyer_maker=True),
            SimpleNamespace(agg_id=9, first_trade_id=149, last_trade_id=150,
                            timestamp_us=124000000, price="11", quantity="3",
                            buyer_maker=False),
            SimpleNamespace(agg_id=10, first_trade_id=190, last_trade_id=200,
                            timestamp_us=125000000, price="12", quantity="4",
                            buyer_maker=True),
        ]
        result = match_samples_to_aggregate_ranges(samples, rows)
        self.assertEqual(set(result["covered"]), {101, 102, 150})
        self.assertEqual(result["uncovered_trade_ids"], [201])
        self.assertEqual(result["covered"][101]["agg_trade_id"], 8)
        self.assertEqual(result["covered"][150]["first_trade_id"], 149)

    def test_rejects_unsorted_or_duplicate_sample_ids(self):
        with self.assertRaisesRegex(ValueError, "sample_trade_ids_not_strictly_increasing"):
            match_samples_to_aggregate_ranges(
                [{"bucket": "before", "trade_id": 2}, {"bucket": "before", "trade_id": 1}], []
            )
        with self.assertRaisesRegex(ValueError, "sample_trade_ids_not_strictly_increasing"):
            match_samples_to_aggregate_ranges(
                [{"bucket": "before", "trade_id": 1}, {"bucket": "before", "trade_id": 1}], []
            )

    def test_rejects_nonleading_rows_and_overlapping_aggregate_ranges(self):
        with self.assertRaisesRegex(ValueError, "sample_contains_nonleading_uncovered_row"):
            match_samples_to_aggregate_ranges([{"bucket": "between", "trade_id": 5}], [])
        rows = [
            SimpleNamespace(agg_id=1, first_trade_id=1, last_trade_id=5,
                            timestamp_us=1000, price="10", quantity="1", buyer_maker=True),
            SimpleNamespace(agg_id=2, first_trade_id=5, last_trade_id=8,
                            timestamp_us=2000, price="11", quantity="1", buyer_maker=False),
        ]
        with self.assertRaisesRegex(ValueError, "aggregate_id_ranges_overlap"):
            match_samples_to_aggregate_ranges([{"bucket": "before", "trade_id": 5}], rows)

    def test_empty_sample_is_not_mislabeled_as_boundary_proof(self):
        result = match_samples_to_aggregate_ranges([], [])
        self.assertEqual(result, {"covered": {}, "uncovered_trade_ids": []})


if __name__ == "__main__":
    unittest.main()
