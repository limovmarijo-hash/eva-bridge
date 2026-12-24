import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from autonomous_loop import AutonomousTaskLoop, ModelObjectiveBacklog
from eva_agent import TaskSupervisor, ToolRegistry, ToolSpec


class AutonomousTaskLoopTests(unittest.TestCase):
    def make_supervisor(self, permission="read"):
        registry = ToolRegistry()
        calls = []
        registry.register(ToolSpec(
            name="work.run", description="Run one bounded test action.",
            handler=lambda args: calls.append(args["item"]) or {"done": args["item"]},
            required_arguments=frozenset({"item"}),
            allowed_arguments=frozenset({"item"}),
            permission=permission,
            approval_required=(permission != "read"),
        ))
        model = Mock()
        model.chat.side_effect = [
            json.dumps({"summary": "First", "steps": [
                {"tool": "work.run", "arguments": {"item": "one"}, "reason": "first"}
            ]}),
            json.dumps({"summary": "Second", "steps": [
                {"tool": "work.run", "arguments": {"item": "two"}, "reason": "second"}
            ]}),
        ]
        return TaskSupervisor(__import__("eva_agent").ModelTaskPlanner(model, registry), registry), calls

    def test_starts_next_task_immediately_after_completion(self):
        supervisor, calls = self.make_supervisor()
        backlog = iter(["Task one", "Task two", None])
        result = AutonomousTaskLoop(supervisor, lambda: next(backlog)).run()
        self.assertEqual(result.status, "completed")
        self.assertEqual([item["objective"] for item in result.completed_tasks], ["Task one", "Task two"])
        self.assertEqual(calls, ["one", "two"])
        self.assertEqual(result.stop_reason, "backlog_empty")

    def test_approval_gate_stops_chain_without_approving(self):
        supervisor, calls = self.make_supervisor(permission="external")
        backlog = iter(["External research", "Must not start"])
        result = AutonomousTaskLoop(supervisor, lambda: next(backlog)).run()
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.stop_reason, "approval_required")
        self.assertEqual(calls, [])
        self.assertEqual(len(result.completed_tasks), 0)

    def test_cycle_has_a_hard_task_limit(self):
        supervisor, calls = self.make_supervisor()
        backlog = iter(["Task one", "Task two", "Task three"])
        result = AutonomousTaskLoop(
            supervisor, lambda: next(backlog), max_tasks_per_cycle=2
        ).run()
        self.assertEqual(result.status, "cycle_limit_reached")
        self.assertEqual(len(result.completed_tasks), 2)
        self.assertEqual(calls, ["one", "two"])

    def test_repeated_objective_stops_instead_of_looping_forever(self):
        supervisor, calls = self.make_supervisor()
        backlog = iter(["Task one", "Task one"])
        result = AutonomousTaskLoop(supervisor, lambda: next(backlog)).run()
        self.assertEqual(result.stop_reason, "repeated_objective")
        self.assertEqual(len(result.completed_tasks), 1)


if __name__ == "__main__":
    unittest.main()
