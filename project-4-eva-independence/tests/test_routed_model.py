import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eva_agent import ModelTaskPlanner, ToolRegistry, ToolSpec
from provider_router import ProviderProfile, RouteRequest
from routed_model import ProviderRoutingError, RoutedModelClient, build_routed_model_client


class RoutedModelClientTests(unittest.TestCase):
    def profile(self, provider_id, locality="local", priority=0, available=True):
        return ProviderProfile(
            provider_id, "test-model", frozenset({"chat", "planning"}),
            "free", locality, available, priority,
        )

    def test_planner_uses_router_selected_model_client(self):
        local = Mock()
        remote = Mock()
        local.chat.return_value = json.dumps({"summary": "local", "steps": []})
        remote.chat.return_value = json.dumps({"summary": "remote", "steps": []})
        routed = RoutedModelClient(
            [self.profile("local"), self.profile("remote", "external", 50)],
            {"local": local, "remote": remote},
        )
        planner = ModelTaskPlanner(routed, ToolRegistry())
        plan = planner.plan("Plan a safe task")
        self.assertEqual(plan.summary, "local")
        local.chat.assert_called_once()
        remote.chat.assert_not_called()

    def test_read_only_view_excludes_write_and_external_tools(self):
        registry = ToolRegistry()
        registry.register(ToolSpec(
            "memory.recall", "Read stored memory", lambda args: {},
            frozenset({"query"}), frozenset({"query"}), "read", False,
        ))
        registry.register(ToolSpec(
            "memory.remember", "Write stored memory", lambda args: {},
            frozenset({"content"}), frozenset({"content"}), "write", True,
        ))
        registry.register(ToolSpec(
            "research.search", "Search public sources", lambda args: {},
            frozenset({"query"}), frozenset({"query"}), "external", True,
        ))
        view = registry.read_only_view()
        self.assertEqual([tool["name"] for tool in view.describe()], ["memory.recall"])

    def test_planner_recovers_to_sole_allowed_read_only_query_tool(self):
        registry = ToolRegistry()
        registry.register(ToolSpec(
            "memory.recall", "Read stored memory", lambda args: {},
            frozenset({"query"}), frozenset({"query"}), "read", False,
        ))
        registry.register(ToolSpec(
            "memory.remember", "Write stored memory", lambda args: {},
            frozenset({"content"}), frozenset({"content"}), "write", True,
        ))
        model = Mock()
        model.chat.return_value = json.dumps({
            "summary": "Attempt write",
            "steps": [{
                "tool": "memory.remember",
                "arguments": {"content": "x"},
                "reason": "Model selected a write tool",
            }],
        })
        planner = ModelTaskPlanner(model, registry.read_only_view())
        objective = "Use only memory.recall to retrieve Project 4 context."
        plan = planner.plan(objective)
        self.assertEqual(len(plan.steps), 1)
        self.assertEqual(plan.steps[0].tool, "memory.recall")
        self.assertEqual(plan.steps[0].arguments, {"query": objective})
        self.assertIn("Read-only fallback", plan.summary)

    def test_chat_json_uses_provider_json_adapter(self):
        class JsonClient:
            def chat(self, messages):
                raise AssertionError("plain chat should not be used for JSON planning")
            def chat_json(self, messages):
                return json.dumps({"summary": "structured", "steps": []})
        client = JsonClient()
        routed = RoutedModelClient([self.profile("local")], {"local": client})
        planner = ModelTaskPlanner(routed, ToolRegistry())
        self.assertEqual(planner.plan("Plan a safe task").summary, "structured")

    def test_capability_and_priority_are_applied_per_request(self):
        basic = Mock()
        specialist = Mock()
        basic.chat.return_value = "basic"
        specialist.chat.return_value = "specialist"
        routed = RoutedModelClient(
            [self.profile("basic"), ProviderProfile(
                "specialist", "special", frozenset({"chat", "planning", "long_context"}),
                "free", "local", True, 4,
            )],
            {"basic": basic, "specialist": specialist},
        )
        result = routed.chat([], route_request=RouteRequest(
            required_capabilities=frozenset({"chat", "long_context"})
        ))
        self.assertEqual(result, "specialist")
        specialist.chat.assert_called_once()
        basic.chat.assert_not_called()

    def test_planner_can_request_capability_specific_provider(self):
        basic = Mock()
        specialist = Mock()
        basic.chat.return_value = json.dumps({"summary": "basic", "steps": []})
        specialist.chat.return_value = json.dumps({"summary": "specialist", "steps": []})
        routed = RoutedModelClient(
            [self.profile("basic"), ProviderProfile(
                "specialist", "special", frozenset({"chat", "planning", "long_context"}),
                "free", "local", True, 4,
            )],
            {"basic": basic, "specialist": specialist},
        )
        planner = ModelTaskPlanner(
            routed, ToolRegistry(),
            route_request=RouteRequest(required_capabilities=frozenset({"chat", "long_context"})),
        )
        self.assertEqual(planner.plan("Handle a long-context task").summary, "specialist")
        specialist.chat.assert_called_once()
        basic.chat.assert_not_called()

    def test_external_provider_needs_explicit_allowance(self):
        remote = Mock()
        remote.chat.return_value = "external"
        routed = RoutedModelClient([self.profile("remote", "external")], {"remote": remote})
        with self.assertRaises(ProviderRoutingError):
            routed.chat([])
        remote.chat.assert_not_called()
        self.assertEqual(routed.chat([], route_request=RouteRequest(
            data_sensitivity="public", allow_external=True
        )), "external")

    def test_private_data_needs_separate_approval(self):
        remote = Mock()
        remote.chat.return_value = "external"
        routed = RoutedModelClient([self.profile("remote", "external")], {"remote": remote})
        with self.assertRaises(ProviderRoutingError):
            routed.chat([], route_request=RouteRequest(
                data_sensitivity="private", allow_external=True
            ))
        remote.chat.assert_not_called()

    def test_paid_and_unknown_cost_providers_are_never_called(self):
        for cost in ("paid", "unknown"):
            provider = ProviderProfile("blocked", "model", frozenset({"chat"}),
                                       cost, "local", True)
            client = Mock()
            routed = RoutedModelClient([provider], {"blocked": client})
            with self.assertRaises(ProviderRoutingError):
                routed.chat([])
            client.chat.assert_not_called()

    def test_falls_back_after_selected_provider_failure(self):
        first, second = Mock(), Mock()
        first.chat.side_effect = RuntimeError("offline")
        second.chat.return_value = "fallback"
        routed = RoutedModelClient(
            [self.profile("first", priority=5), self.profile("second")],
            {"first": first, "second": second},
        )
        self.assertEqual(routed.chat([]), "fallback")
        first.chat.assert_called_once()
        second.chat.assert_called_once()

    def test_unavailable_primary_is_excluded_before_call(self):
        unavailable, available = Mock(), Mock()
        available.chat.return_value = "available"
        routed = RoutedModelClient(
            [self.profile("offline", available=False), self.profile("online")],
            {"offline": unavailable, "online": available},
        )
        self.assertEqual(routed.chat([]), "available")
        unavailable.chat.assert_not_called()

    def test_calls_do_not_leak_route_policy_between_requests(self):
        remote = Mock()
        remote.chat.return_value = "remote"
        routed = RoutedModelClient(
            [self.profile("remote", "external")], {"remote": remote},
        )
        with self.assertRaises(ProviderRoutingError):
            routed.chat([])
        self.assertEqual(routed.chat([], route_request=RouteRequest(
            data_sensitivity="public", allow_external=True
        )), "remote")
        with self.assertRaises(ProviderRoutingError):
            routed.chat([])
        self.assertEqual(remote.chat.call_count, 1)

    def test_endpoint_factory_uses_profile_model_and_explicit_configuration(self):
        calls = []
        def factory(**kwargs):
            calls.append(kwargs)
            return Mock()
        profile = self.profile("local")
        routed = build_routed_model_client(
            [profile],
            {"local": {"provider": "ollama", "base_url": "http://127.0.0.1:11434",
                       "api_key": None, "timeout": 30}},
            client_factory=factory,
        )
        self.assertIsInstance(routed, RoutedModelClient)
        self.assertEqual(calls, [{
            "provider": "ollama", "base_url": "http://127.0.0.1:11434",
            "model": profile.model, "api_key": None, "timeout": 30,
        }])

    def test_endpoint_factory_rejects_unknown_or_incomplete_config(self):
        with self.assertRaisesRegex(ValueError, "unknown providers"):
            build_routed_model_client([], {"typo": {"provider": "ollama", "base_url": "x"}})
        with self.assertRaisesRegex(ValueError, "base_url"):
            build_routed_model_client(
                [self.profile("local")], {"local": {"provider": "ollama"}}
            )

    def test_duplicate_provider_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            RoutedModelClient([self.profile("same"), self.profile("same")], {})


if __name__ == "__main__":
    unittest.main()
