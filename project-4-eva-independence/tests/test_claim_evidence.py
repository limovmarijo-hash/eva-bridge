import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from claim_evidence import assess_research_report, review_claim_evidence, validate_claim_evidence


class ClaimEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.report = SimpleNamespace(sources=[
            SimpleNamespace(
                source_id="s1", url="https://alpha.example/a", title="A",
                content="The measured value increased by 12 percent. Author: Research team. Original source: Shared national dataset 2025.",
                domain="alpha.example",
            ),
            SimpleNamespace(
                source_id="s2", url="https://beta.example/b", title="B",
                content="The measured value decreased by 4 percent. Author: Research team. Original source: Shared national dataset 2025.",
                domain="beta.example",
            ),
            SimpleNamespace(
                source_id="s3", url="https://gamma.example/c", title="C",
                content="The report describes the measurement process.",
                domain="gamma.example",
            ),
        ])

    @staticmethod
    def response(stance, quote, upstream="Shared national dataset 2025"):
        return {
            "stance": stance, "quote": quote,
            "rationale": "Classification follows the quoted passage.",
            "author": "Research team", "publisher": None, "funder": None,
            "underlying_primary_source": upstream,
            "dependency_quotes": {
                "author": "Author: Research team.",
                **({"underlying_primary_source": "Original source: Shared national dataset 2025."}
                   if upstream is not None else {}),
            },
        }

    def test_detects_opposing_evidence_and_shared_upstream_dependency(self):
        def reviewer(prompt):
            source = json.loads(prompt.split("SOURCE_JSON:", 1)[1])
            if source["source_id"] == "s1":
                return self.response("supporting", "The measured value increased by 12 percent.")
            if source["source_id"] == "s2":
                return self.response("contradicting", "The measured value decreased by 4 percent.")
            raw = self.response("neutral", "")
            raw["author"] = None
            raw["underlying_primary_source"] = None
            raw["dependency_quotes"] = {}
            return raw
        result = review_claim_evidence(self.report, "The value increased.", reviewer)
        self.assertEqual(result.provisional_verdict, "mixed")
        self.assertEqual(len(result.conflicts), 1)
        self.assertIn("upstream:shared national dataset 2025", result.conflicts[0].shared_dependencies)
        self.assertEqual(len(result.evidence), 3)
        self.assertTrue(result.dependency_groups)

    def test_rejects_model_invented_quote(self):
        def reviewer(prompt):
            return self.response("supporting", "This sentence is not in the source.")
        with self.assertRaisesRegex(ValueError, "exact quote"):
            review_claim_evidence(self.report, "Claim", reviewer)

    def test_different_domains_alone_are_not_claimed_independent(self):
        def reviewer(prompt):
            source = json.loads(prompt.split("SOURCE_JSON:", 1)[1])
            raw = self.response("insufficient", "", None)
            raw["author"] = None
            raw["dependency_quotes"] = {}
            if source["source_id"] == "s1":
                raw["stance"] = "supporting"
                raw["quote"] = "The measured value increased by 12 percent."
            elif source["source_id"] == "s2":
                raw["stance"] = "supporting"
                raw["quote"] = "The measured value decreased by 4 percent."
            return raw
        result = review_claim_evidence(self.report, "Claim", reviewer)
        self.assertEqual(result.provisional_verdict, "supporting_evidence_found")
        self.assertEqual(result.dependency_groups, ())
        self.assertIn("do not prove", result.limitation)

    def test_end_to_end_combines_quality_direction_and_conflict(self):
        def evidence_reviewer(prompt):
            source = json.loads(prompt.split("SOURCE_JSON:", 1)[1])
            if source["source_id"] == "s1":
                return self.response("supporting", "The measured value increased by 12 percent.")
            if source["source_id"] == "s2":
                return self.response("contradicting", "The measured value decreased by 4 percent.")
            raw = self.response("neutral", "")
            raw["author"] = None
            raw["underlying_primary_source"] = None
            raw["dependency_quotes"] = {}
            return raw

        def quality_reviewer(prompt):
            source = json.loads(prompt.split("SOURCE_JSON:", 1)[1])
            quote = source["content"]
            return {
                "source_type": "primary", "author": "Research team",
                "publisher": "Research institute", "published_at": "2025-01-01",
                "peer_reviewed": True, "funding_disclosed": True,
                "ratings": {
                    "authority": 4, "directness": 4, "methodology": 4,
                    "currency": 4, "relevance": 4, "transparency": 4, "balance": 4,
                },
                "evidence_quotes": {key: quote for key in (
                    "authority", "directness", "methodology", "currency",
                    "relevance", "transparency", "balance",
                )},
                "rationale": "The retrieved source content supports these ratings.",
            }

        result = assess_research_report(
            self.report, "The value increased.",
            evidence_reviewer, quality_reviewer,
        )
        self.assertEqual(result.claim_evidence.provisional_verdict, "mixed")
        self.assertEqual(len(result.claim_evidence.conflicts), 1)
        self.assertEqual(len(result.source_quality), 3)
        self.assertEqual(result.source_quality[0]["score"], 80.0)



    def test_normalizes_whitespace_in_verified_dependency_metadata(self):
        source = {
            "source_id": "s-whitespace",
            "content": "Author: Research\\tteam.\\nPublisher: Example Institute.",
        }
        raw = {
            "stance": "insufficient",
            "quote": "",
            "rationale": "No directional evidence is present.",
            "author": "Research team",
            "publisher": "Example Institute",
            "funder": None,
            "underlying_primary_source": None,
            "dependency_quotes": {
                "author": "Author: Research\\tteam.",
                "publisher": "Publisher: Example Institute.",
            },
        }
        validated = validate_claim_evidence(source, raw)
        self.assertEqual(validated.author, "Research team")
        self.assertEqual(validated.publisher, "Example Institute")

    def test_rejects_unquoted_or_invented_dependency_metadata(self):
        source = {
            "source_id": "s1",
            "content": self.report.sources[0].content,
        }
        raw = self.response(
            "supporting", "The measured value increased by 12 percent."
        )
        raw["underlying_primary_source"] = "Invented upstream study"
        with self.assertRaisesRegex(ValueError, "exact quote containing"):
            validate_claim_evidence(source, raw)

if __name__ == "__main__":
    unittest.main()
