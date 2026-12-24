import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from provider_router import ProviderProfile, RouteRequest, select_provider


class ProviderRouterTests(unittest.TestCase):
    def setUp(self):
        self.local = ProviderProfile(
            "ollama", "qwen2.5:0.5b",
            frozenset({"chat", "croatian"}), "free", "local", True,
        )
        self.external = ProviderProfile(
            "remote-free", "community-model",
            frozenset({"chat", "croatian", "long_context"}),
            "free", "external", True, priority=10,
        )

    def test_local_provider_is_preferred_over_higher_priority_external(self):
        result = select_provider(
            [self.external, self.local],
            RouteRequest(frozenset({"chat"}), data_sensitivity="private"),
        )
        self.assertEqual(result.selected.provider_id, "ollama")
        self.assertEqual(result.fallbacks, ())

    def test_external_provider_is_rejected_by_default(self):
        result = select_provider([self.external], RouteRequest())
        self.assertIsNone(result.selected)
        self.assertIn(("remote-free", "external_provider_disabled"), result.rejected)

    def test_external_public_data_requires_explicit_allowance(self):
        result = select_provider(
            [self.external],
            RouteRequest(data_sensitivity="public", allow_external=True),
        )
        self.assertEqual(result.selected.provider_id, "remote-free")

    def test_external_private_data_requires_separate_data_approval(self):
        request = RouteRequest(
            data_sensitivity="private", allow_external=True,
            external_data_approved=False,
        )
        result = select_provider([self.external], request)
        self.assertIsNone(result.selected)
        self.assertIn(("remote-free", "external_data_not_approved"), result.rejected)

    def test_external_private_data_can_be_allowed_explicitly(self):
        request = RouteRequest(
            data_sensitivity="private", allow_external=True,
            external_data_approved=True,
        )
        result = select_provider([self.external], request)
        self.assertEqual(result.selected.provider_id, "remote-free")

    def test_paid_and_unknown_cost_are_never_used_in_free_only_mode(self):
        paid = ProviderProfile("paid", "model", frozenset({"chat"}), "paid", "local", True)
        unknown = ProviderProfile("unknown", "model", frozenset({"chat"}), "unknown", "local", True)
        result = select_provider([paid, unknown], RouteRequest())
        self.assertIsNone(result.selected)
        self.assertEqual(
            {reason for _, reason in result.rejected},
            {"not_verified_free"},
        )

    def test_unavailable_provider_is_rejected(self):
        unavailable = ProviderProfile(
            "offline", "model", frozenset({"chat"}), "free", "local", False
        )
        result = select_provider([unavailable], RouteRequest())
        self.assertIsNone(result.selected)
        self.assertIn(("offline", "unavailable"), result.rejected)

    def test_missing_capability_is_rejected(self):
        result = select_provider(
            [self.local], RouteRequest(frozenset({"vision"}))
        )
        self.assertIsNone(result.selected)
        self.assertIn(("ollama", "missing_capability"), result.rejected)

    def test_local_fallback_order_is_deterministic(self):
        second = ProviderProfile(
            "local-second", "model", frozenset({"chat"}),
            "free", "local", True, priority=1,
        )
        result = select_provider([self.local, second], RouteRequest())
        self.assertEqual(result.selected.provider_id, "local-second")
        self.assertEqual(result.fallbacks, (self.local,))

    def test_duplicate_provider_ids_are_reported(self):
        result = select_provider([self.local, self.local], RouteRequest())
        self.assertEqual(result.selected.provider_id, "ollama")
        self.assertIn(("ollama", "duplicate_provider_id"), result.rejected)

    def test_no_provider_is_selected_when_no_candidate_is_eligible(self):
        result = select_provider([], RouteRequest())
        self.assertIsNone(result.selected)
        self.assertFalse(result.fallbacks)
        self.assertTrue(result.reason)


if __name__ == "__main__":
    unittest.main()
