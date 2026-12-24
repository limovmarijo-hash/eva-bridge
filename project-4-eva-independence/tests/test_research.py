import hashlib
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eva_agent import ApprovalGrant, ModelTaskPlanner, TaskJournal, TaskSupervisor, ToolRegistry
from research import (
    ResearchEngine, ResearchReport, SearchHit, SourceEvidence, assess_claim,
    create_free_public_research_engine, register_research_tool,
)


class FakeSearch:
    def __init__(self, hits):
        self.hits = hits
        self.queries = []
    def search(self, query, limit):
        self.queries.append((query, limit))
        return self.hits[:limit]


class FakeFetcher:
    def __init__(self, pages=None, failures=None):
        self.pages = pages or {}
        self.failures = failures or {}
        self.calls = []
    def fetch(self, url, max_chars):
        self.calls.append((url, max_chars))
        if url in self.failures:
            raise self.failures[url]
        return self.pages.get(url, "")


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.clock = lambda: datetime(2026, 12, 24, tzinfo=timezone.utc)

    def test_default_free_engine_uses_builtin_public_adapters(self):
        engine = create_free_public_research_engine()
        self.assertIsInstance(engine, ResearchEngine)
        self.assertEqual(type(engine.search_provider).__name__, "DuckDuckGoHTMLSearchProvider")
        self.assertEqual(type(engine.source_fetcher).__name__, "SafePublicSourceFetcher")

    def test_records_url_timestamp_and_content_hash_for_each_source(self):
        hits = [
            SearchHit("https://alpha.example.org/a", "Alpha", "snippet A"),
            SearchHit("https://beta.example.net/b", "Beta", "snippet B"),
        ]
        pages = {
            hits[0].url: "Evidence from alpha.",
            hits[1].url: "Evidence from beta.",
        }
        engine = ResearchEngine(FakeSearch(hits), FakeFetcher(pages), clock=self.clock)
        report = engine.research("public policy", min_independent_domains=2)
        self.assertEqual(report.status, "sufficient_source_diversity")
        self.assertEqual(len(report.sources), 2)
        self.assertEqual(
            report.sources[0].content_sha256,
            hashlib.sha256(report.sources[0].content.encode()).hexdigest(),
        )
        self.assertTrue(report.sources[0].retrieved_at.startswith("2026-12-24"))
        self.assertEqual(len(report.independent_domains), 2)

    def test_same_publisher_subdomains_do_not_count_as_independent(self):
        hits = [
            SearchHit("https://news.example.com/a", "One"),
            SearchHit("https://research.example.com/b", "Two"),
        ]
        fetcher = FakeFetcher({hit.url: "Some content" for hit in hits})
        report = ResearchEngine(FakeSearch(hits), fetcher, clock=self.clock).research(
            "topic", min_independent_domains=2
        )
        self.assertEqual(report.status, "insufficient_independent_sources")
        self.assertEqual(len(report.sources), 1)
        self.assertEqual(report.rejected[0][1], "duplicate_publisher_domain")

    def test_rejects_http_localhost_private_ip_and_nonstandard_port(self):
        urls = [
            "http://example.org/a",
            "https://localhost/a",
            "https://127.0.0.1/a",
            "https://example.org:8443/a",
        ]
        hits = [SearchHit(url, "bad") for url in urls]
        fetcher = FakeFetcher()
        report = ResearchEngine(FakeSearch(hits), fetcher, clock=self.clock).research(
            "topic", min_independent_domains=1
        )
        self.assertEqual(len(report.sources), 0)
        self.assertEqual(len(report.rejected), 4)
        self.assertEqual(fetcher.calls, [])

    def test_rejects_secret_bearing_query_before_search(self):
        search = FakeSearch([])
        engine = ResearchEngine(search, FakeFetcher(), clock=self.clock)
        with self.assertRaisesRegex(ValueError, "secret-bearing"):
            engine.research("Find my api_key and use it")
        self.assertEqual(search.queries, [])

    def test_rejects_overlong_query_and_invalid_limits(self):
        engine = ResearchEngine(FakeSearch([]), FakeFetcher(), clock=self.clock)
        with self.assertRaises(ValueError):
            engine.research("x" * 501)
        with self.assertRaises(ValueError):
            engine.research("topic", max_results=11)

    def test_fetch_failures_are_reported_without_losing_other_sources(self):
        hits = [
            SearchHit("https://alpha.example.org/a", "Alpha"),
            SearchHit("https://beta.example.net/b", "Beta"),
        ]
        fetcher = FakeFetcher(
            {hits[1].url: "Fetched"},
            {hits[0].url: TimeoutError()},
        )
        report = ResearchEngine(FakeSearch(hits), fetcher, clock=self.clock).research(
            "topic", min_independent_domains=1
        )
        self.assertEqual(len(report.sources), 1)
        self.assertIn("fetch_failed:TimeoutError", report.rejected[0][1])

    def test_empty_sources_do_not_count(self):
        hit = SearchHit("https://alpha.example.org/a", "Alpha")
        report = ResearchEngine(FakeSearch([hit]), FakeFetcher(), clock=self.clock).research(
            "topic", min_independent_domains=1
        )
        self.assertEqual(report.status, "insufficient_independent_sources")
        self.assertEqual(len(report.sources), 0)

    def test_claim_assessment_requires_real_sources_and_independent_domains(self):
        hits = [
            SearchHit("https://alpha.example.org/a", "Alpha"),
            SearchHit("https://beta.example.net/b", "Beta"),
        ]
        report = ResearchEngine(
            FakeSearch(hits),
            FakeFetcher({hit.url: "Evidence text" for hit in hits}),
            clock=self.clock,
        ).research("topic", min_independent_domains=2)
        ids = [source.source_id for source in report.sources]
        reviewer = lambda claim, evidence: {
            "verdict": "provisionally_supported",
            "rationale": "Both sources contain relevant evidence.",
            "supporting_source_ids": ids,
            "contradicting_source_ids": [],
        }
        assessment = assess_claim("The claim", report, reviewer)
        self.assertEqual(assessment.verdict, "provisionally_supported")
        self.assertEqual(len(assessment.supporting_domains), 2)

    def test_claim_assessment_rejects_fabricated_citation(self):
        hit = SearchHit("https://alpha.example.org/a", "Alpha")
        report = ResearchEngine(
            FakeSearch([hit]), FakeFetcher({hit.url: "Evidence"}),
            clock=self.clock,
        ).research("topic", min_independent_domains=1)
        reviewer = lambda claim, evidence: {
            "verdict": "provisionally_supported",
            "rationale": "Claim is supported.",
            "supporting_source_ids": ["invented-source"],
            "contradicting_source_ids": [],
        }
        with self.assertRaisesRegex(ValueError, "not retrieved"):
            assess_claim("The claim", report, reviewer, min_independent_domains=1)

    def test_claim_assessment_rejects_single_domain_as_independent_confirmation(self):
        hit = SearchHit("https://alpha.example.org/a", "Alpha")
        report = ResearchEngine(
            FakeSearch([hit]), FakeFetcher({hit.url: "Evidence"}),
            clock=self.clock,
        ).research("topic", min_independent_domains=1)
        source_id = report.sources[0].source_id
        reviewer = lambda claim, evidence: {
            "verdict": "provisionally_supported",
            "rationale": "One source.",
            "supporting_source_ids": [source_id],
            "contradicting_source_ids": [],
        }
        with self.assertRaisesRegex(ValueError, "independent source domains"):
            assess_claim("The claim", report, reviewer)

    def test_research_tool_requires_approval_before_external_call(self):
        search = FakeSearch([SearchHit("https://alpha.example.org/a", "Alpha")])
        engine = ResearchEngine(search, FakeFetcher({ "https://alpha.example.org/a": "text" }),
                                clock=self.clock)
        registry = ToolRegistry()
        register_research_tool(registry, engine)
        result = registry.execute("research.search", {"query": "topic"})
        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(search.queries, [])
        approved = registry.execute("research.search", {"query": "topic"}, approved=True)
        self.assertEqual(approved["status"], "ok")
        self.assertEqual(len(search.queries), 1)


    def test_agent_supervisor_approval_journal_and_claim_review_end_to_end(self):
        hits = [
            SearchHit("https://alpha.example.org/a", "Alpha"),
            SearchHit("https://beta.example.net/b", "Beta"),
        ]
        search = FakeSearch(hits)
        fetcher = FakeFetcher({hit.url: "Evidence for the public claim." for hit in hits})
        engine = ResearchEngine(search, fetcher, clock=self.clock)
        registry = ToolRegistry()
        register_research_tool(registry, engine)

        model = type("PlannerModel", (), {
            "chat": lambda self, messages: json.dumps({
                "summary": "Gather and assess public evidence.",
                "steps": [{
                    "tool": "research.search",
                    "arguments": {"query": "public policy", "max_results": 2},
                    "reason": "Retrieve public sources before assessing the claim.",
                }],
            })
        })()
        with tempfile.TemporaryDirectory() as directory:
            journal = TaskJournal(Path(directory) / "tasks.sqlite3")
            supervisor = TaskSupervisor(ModelTaskPlanner(model, registry), registry, journal)
            plan = supervisor.plan("Research a public policy claim")

            paused = supervisor.run_read_only(plan)
            self.assertEqual(paused["status"], "approval_required")
            self.assertEqual(search.queries, [])
            self.assertEqual(fetcher.calls, [])
            self.assertEqual(journal.get_state(plan.task_id)["status"], "awaiting_approval")

            executed = supervisor.execute_step(
                plan, 0,
                approval=ApprovalGrant("supervisor", "Approved this public research query."),
            )
            self.assertEqual(executed["status"], "ok")
            self.assertEqual(len(search.queries), 1)
            self.assertEqual(len(fetcher.calls), 2)

            state = journal.get_state(plan.task_id)
            self.assertEqual(state["status"], "completed")
            self.assertEqual(state["steps"][0]["status"], "ok")
            self.assertEqual(len(state["steps"][0]["result"]["result"]["sources"]), 2)
            events = journal.audit_events(plan.task_id)
            self.assertEqual(events[-1]["payload"]["approval"]["approved_by"], "supervisor")

            payload = executed["result"]
            sources = tuple(SourceEvidence(**item) for item in payload["sources"])
            report = ResearchReport(
                query=payload["query"],
                status=payload["status"],
                sources=sources,
                independent_domains=tuple(payload["independent_domains"]),
                rejected=tuple(tuple(item) for item in payload["rejected"]),
                generated_at=payload["generated_at"],
            )
            source_ids = [source.source_id for source in report.sources]
            assessment = assess_claim(
                "The public policy claim is supported.",
                report,
                lambda claim, evidence: {
                    "verdict": "provisionally_supported",
                    "rationale": "The reviewer found supporting material in both retrieved sources.",
                    "supporting_source_ids": source_ids,
                    "contradicting_source_ids": [],
                },
            )
            self.assertEqual(assessment.verdict, "provisionally_supported")
            self.assertEqual(len(assessment.supporting_domains), 2)

if __name__ == "__main__":
    unittest.main()
