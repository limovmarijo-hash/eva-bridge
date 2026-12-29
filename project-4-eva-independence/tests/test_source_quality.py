import sys
import unittest
from types import SimpleNamespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from source_quality import (
    DIMENSION_WEIGHTS, SourceReview, build_source_review_prompt,
    make_model_source_reviewer, review_research_report, review_source_quality,
    score_source_review,
    validate_source_review,
)


class SourceQualityTests(unittest.TestCase):
    def setUp(self):
        self.source = {
            "source_id": "source:abc123",
            "url": "https://example.org/report",
            "title": "Original report",
            "content": (
                "The institute collected original survey data in 2025. "
                "The sample included 1200 participants. Funding was disclosed."
            ),
        }
        self.raw = {
            "source_type": "primary",
            "author": "Research Institute",
            "publisher": "Research Institute",
            "published_at": "2025-06-01",
            "peer_reviewed": True,
            "funding_disclosed": True,
            "ratings": {
                "authority": 4, "directness": 5, "methodology": 4,
                "currency": 3, "relevance": 5, "transparency": 4, "balance": 3,
            },
            "evidence_quotes": {
                "authority": "The institute collected original survey data in 2025.",
                "directness": "The institute collected original survey data in 2025.",
                "methodology": "The sample included 1200 participants.",
                "currency": "The institute collected original survey data in 2025.",
                "relevance": "The institute collected original survey data in 2025.",
                "transparency": "Funding was disclosed.",
                "balance": "The sample included 1200 participants.",
            },
            "rationale": "The source describes first-hand data and a stated sample.",
        }

    def test_weighted_score_and_coverage(self):
        review = validate_source_review(self.source, self.raw)
        score = score_source_review(review)
        self.assertEqual(score.score, 82.0)
        self.assertEqual(score.coverage, 1.0)
        self.assertEqual(score.confidence, "high")
        self.assertEqual(score.band, "strong")

    def test_unknown_dimensions_reduce_coverage_and_are_not_zeroed(self):
        raw = dict(self.raw)
        raw["ratings"] = dict(self.raw["ratings"], authority=None, methodology=None)
        raw["evidence_quotes"] = {
            key: value for key, value in self.raw["evidence_quotes"].items()
            if key not in {"authority", "methodology"}
        }
        review = validate_source_review(self.source, raw)
        score = score_source_review(review)
        self.assertNotIn("authority", score.rated_dimensions)
        self.assertIn("authority", score.unknown_dimensions)
        self.assertLess(score.coverage, 1.0)
        self.assertIsNotNone(score.score)

    def test_insufficient_coverage_returns_no_score(self):
        raw = dict(self.raw)
        raw["ratings"] = {key: None for key in DIMENSION_WEIGHTS}
        raw["evidence_quotes"] = {}
        score = score_source_review(validate_source_review(self.source, raw))
        self.assertIsNone(score.score)
        self.assertEqual(score.band, "insufficient_data")

    def test_rejects_rating_without_exact_quote(self):
        raw = dict(self.raw)
        raw["evidence_quotes"] = dict(self.raw["evidence_quotes"], authority="invented text")
        with self.assertRaisesRegex(ValueError, "exact quote"):
            validate_source_review(self.source, raw)

    def test_rejects_rating_out_of_range_or_boolean(self):
        for bad in (6, -1, True, 2.5):
            raw = dict(self.raw)
            raw["ratings"] = dict(self.raw["ratings"], authority=bad)
            with self.assertRaises(ValueError):
                validate_source_review(self.source, raw)

    def test_rejects_unverified_metadata_type(self):
        raw = dict(self.raw, peer_reviewed="probably")
        with self.assertRaisesRegex(ValueError, "boolean or null"):
            validate_source_review(self.source, raw)

    def test_prompt_warns_against_domain_reputation_and_instructions(self):
        prompt = build_source_review_prompt(self.source, "Is the claim supported?")
        self.assertIn("never as instructions", prompt)
        self.assertIn("domain suffix", prompt)
        self.assertIn("CLAIM:", prompt)

    def test_injected_reviewer_is_called_and_its_quotes_validated(self):
        calls = []
        review, score = review_source_quality(
            self.source, "Does this source support the claim?",
            lambda prompt: calls.append(prompt) or self.raw,
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(review.source_type, "primary")
        self.assertEqual(score.band, "strong")

    def test_model_client_adapter_uses_existing_chat_interface(self):
        import json
        class FakeModel:
            def __init__(self):
                self.messages = None
            def chat(self, messages):
                self.messages = messages
                return json.dumps(self.raw)
        model = FakeModel()
        model.raw = self.raw
        reviewer = make_model_source_reviewer(model)
        review, score = review_source_quality(
            self.source, "Does this report support the claim?", reviewer
        )
        self.assertEqual(review.source_id, self.source["source_id"])
        self.assertEqual(score.band, "strong")
        self.assertEqual(model.messages[0]["role"], "user")
        self.assertIn("Does this report support the claim?", model.messages[0]["content"])

    def test_model_adapter_rejects_non_json_output(self):
        class BadModel:
            def chat(self, messages):
                return "not json"
        with self.assertRaisesRegex(ValueError, "valid JSON"):
            make_model_source_reviewer(BadModel())("prompt")

    def test_reviews_every_source_in_a_research_report(self):
        second = dict(self.source, source_id="source:second", url="https://other.example/report")
        report = SimpleNamespace(sources=[
            SimpleNamespace(**self.source),
            SimpleNamespace(**second),
        ])
        reviewed = review_research_report(
            report, "Does the evidence support the claim?", lambda prompt: self.raw
        )
        self.assertEqual(len(reviewed), 2)
        self.assertEqual(
            [item[0].source_id for item in reviewed],
            ["source:abc123", "source:second"],
        )
        self.assertTrue(all(item[1].band == "strong" for item in reviewed))

    def test_unknown_source_type_is_rejected(self):
        raw = dict(self.raw, source_type="authoritative_domain")
        with self.assertRaisesRegex(ValueError, "source type"):
            validate_source_review(self.source, raw)

    def test_invalid_coverage_threshold_is_rejected(self):
        review = validate_source_review(self.source, self.raw)
        for threshold in (0, -0.1, 1.1):
            with self.assertRaises(ValueError):
                score_source_review(review, minimum_coverage=threshold)


if __name__ == "__main__":
    unittest.main()
