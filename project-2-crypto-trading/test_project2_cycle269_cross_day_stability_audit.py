import unittest
from decimal import Decimal

from project2_cycle269_cross_day_stability_audit import AuditError, build_audit
from project2_linear_training_sequence_audit import archive_specs


def fixture_report():
    archives = []
    for index, spec in enumerate(archive_specs()):
        scenarios = {}
        for latency in ("100ms", "250ms", "500ms"):
            features = {}
            for feature in ("microprice_displacement", "five_level_depth_imbalance"):
                horizons = {}
                for horizon in ("1000ms", "5000ms", "30000ms"):
                    mean = Decimal((index % 4) - 1) / Decimal("10")
                    sample_count = 100 + index
                    common = {"samples": sample_count, "gross_mean_bp": str(mean)}
                    horizons[horizon] = {
                        "signal": common,
                        "random_direction_control": {"samples": sample_count, "gross_mean_bp": "0.01"},
                        "always_long_control": {"samples": sample_count, "gross_mean_bp": "-0.02"},
                    }
                features[feature] = {"horizons": horizons}
            scenarios[latency] = features
        archives.append({
            "symbol": spec["symbol"],
            "date_utc": spec["date"],
            "archive_bytes": spec["expected_size"],
            "archive_sha256": spec["expected_sha256"],
            "zip_crc_checked": True,
            "diagnostic": {"latency_scenarios": scenarios},
        })
    return {
        "status": "TRAINING_BOOK_PRESSURE_MARKOUTS_COMPLETED",
        "archives_processed": 8,
        "archives": archives,
    }


class CrossDayStabilityAuditTests(unittest.TestCase):
    def test_builds_all_36_cells_with_sample_weighted_controls(self):
        result = build_audit(fixture_report())
        self.assertEqual(result["status"], "TRAINING_CROSS_DAY_STABILITY_AUDIT_COMPLETED")
        self.assertEqual(result["archives_processed"], 8)
        self.assertEqual(result["cell_count"], 36)
        first = result["cells"][0]
        self.assertEqual(first["samples_total"], sum(100 + i for i in range(4)))
        self.assertEqual(Decimal(first["random_control_gross_mean_bp"]), Decimal("0.01"))
        self.assertEqual(Decimal(first["always_long_gross_mean_bp"]), Decimal("-0.02"))
        self.assertEqual(first["positive_training_days"], 2)
        self.assertEqual(first["negative_training_days"], 1)

    def test_rejects_missing_or_duplicate_archive(self):
        report = fixture_report()
        report["archives"].pop()
        report["archives_processed"] = 7
        with self.assertRaisesRegex(AuditError, "exactly_eight"):
            build_audit(report)
        report = fixture_report()
        report["archives"][1] = dict(report["archives"][0])
        with self.assertRaisesRegex(AuditError, "duplicate_archive_identity"):
            build_audit(report)

    def test_rejects_unpinned_archive_or_missing_crc_check(self):
        report = fixture_report()
        report["archives"][0]["archive_sha256"] = "0" * 64
        with self.assertRaisesRegex(AuditError, "sha256"):
            build_audit(report)
        report = fixture_report()
        report["archives"][0]["zip_crc_checked"] = False
        with self.assertRaisesRegex(AuditError, "crc_not_verified"):
            build_audit(report)

    def test_rejects_control_sample_mismatch_and_nonfinite_decimal(self):
        report = fixture_report()
        cell = report["archives"][0]["diagnostic"]["latency_scenarios"]["100ms"]["microprice_displacement"]["horizons"]["1000ms"]
        cell["random_direction_control"]["samples"] += 1
        with self.assertRaisesRegex(AuditError, "sample_count_mismatch"):
            build_audit(report)
        report = fixture_report()
        cell = report["archives"][0]["diagnostic"]["latency_scenarios"]["100ms"]["microprice_displacement"]["horizons"]["1000ms"]
        cell["signal"]["gross_mean_bp"] = "NaN"
        with self.assertRaisesRegex(AuditError, "non_finite"):
            build_audit(report)


if __name__ == "__main__":
    unittest.main()
