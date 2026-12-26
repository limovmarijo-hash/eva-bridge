"""Regression tests for deterministic Project 4 completion-event identity."""
import datetime as dt
import unittest

from development_handoff import build_handoff_event


class HandoffEventIdentityRegressionTests(unittest.TestCase):
    def task(self):
        return {
            "task_id": "manual-roundtrip-diagnostic-20261225-1300",
            "objective": "Provjeri stvarni GPT–EVA povratni handoff nakon ponovnog pokretanja Local Bridgea i GPT Consumer zadatka.",
            "summary": "Kontrolirani dijagnostički događaj: pokreni novi GPT razgovor, zabilježi korelirani odgovor i provjeri povrat u EVA inbox. Ne mijenjaj kod, postavke, baze ni modele.",
            "status": "completed",
            "completed_steps": 1,
        }

    def test_real_diagnostic_event_id_matches_stable_sha256_identity(self):
        event = build_handoff_event(
            self.task(),
            now=dt.datetime(2026, 12, 25, 12, 9, 17, tzinfo=dt.timezone.utc),
        )
        self.assertEqual(event["event_id"], "0837fbdf2efd00e75d9b78900508c120")
        self.assertEqual(event["task"]["task_id"], "manual-roundtrip-diagnostic-20261225-1300")

    def test_event_identity_is_independent_of_timestamp(self):
        first = build_handoff_event(
            self.task(),
            now=dt.datetime(2026, 12, 25, 12, 9, 17, tzinfo=dt.timezone.utc),
        )
        second = build_handoff_event(
            self.task(),
            now=dt.datetime(2026, 12, 26, 8, 0, 0, tzinfo=dt.timezone.utc),
        )
        self.assertEqual(first["event_id"], second["event_id"])
        self.assertNotEqual(first["created_at"], second["created_at"])

    def test_diagnostic_metadata_remains_minimal_and_expiring(self):
        event = build_handoff_event(
            self.task(),
            now=dt.datetime(2026, 12, 25, 12, 9, 17, tzinfo=dt.timezone.utc),
        )
        self.assertEqual(
            set(event),
            {"schema_version", "event_id", "event_type", "created_at", "expires_at", "task", "source"},
        )
        self.assertEqual(
            set(event["task"]),
            {"task_id", "objective", "summary", "status", "completed_steps"},
        )
        self.assertEqual(event["expires_at"], "2026-12-26T12:09:17+00:00")


if __name__ == "__main__":
    unittest.main()
