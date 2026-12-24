import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eva_agent import (
    ApprovalGrant, ModelTaskPlanner, TaskJournal, TaskSupervisor,
    ToolRegistry, ToolSpec,
)


class ToolRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = ToolRegistry()
        self.calls = []
        self.registry.register(ToolSpec(
            name="test.read",
            description="A read-only test tool.",
            handler=lambda args: self.calls.append(args) or {"value": 7},
            required_arguments=frozenset({"query"}),
            allowed_arguments=frozenset({"query"}),
            permission="read",
        ))
        self.registry.register(ToolSpec(
            name="test.write",
            description="A mutating test tool.",
            handler=lambda args: self.calls.append(args) or {"saved": True},
            required_arguments=frozenset({"value"}),
            allowed_arguments=frozenset({"value"}),
            permission="write",
        ))

    def test_read_tool_executes_without_approval(self):
        result = self.registry.execute("test.read", {"query": "hello"})
        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(self.calls), 1)

    def test_write_tool_is_blocked_without_approval(self):
        result = self.registry.execute("test.write", {"value": "x"})
        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(self.calls, [])

    def test_write_tool_executes_only_after_explicit_approval(self):
        result = self.registry.execute("test.write", {"value": "x"}, approved=True)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(self.calls), 1)

    def test_unknown_tool_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not allowlisted"):
            self.registry.execute("os.shell", {"command": "whoami"}, approved=True)

    def test_unexpected_and_missing_arguments_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Missing required"):
            self.registry.execute("test.read", {})
        with self.assertRaisesRegex(ValueError, "Unexpected tool"):
            self.registry.execute("test.read", {"query": "x", "extra": True})

    def test_non_read_permissions_always_require_approval(self):
        tool = ToolSpec(
            name="test.external",
            description="An external action.",
            handler=lambda args: True,
            permission="external",
            approval_required=False,
        )
        self.assertTrue(tool.approval_required)

    def test_duplicate_tool_registration_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "already registered"):
            self.registry.register(self.registry.get("test.read"))


class PlannerAndSupervisorTests(unittest.TestCase):
    def setUp(self):
        self.registry = ToolRegistry()
        self.calls = []
        self.registry.register(ToolSpec(
            name="memory.lookup",
            description="Read a test memory.",
            handler=lambda args: self.calls.append(("read", args)) or ["found"],
            required_arguments=frozenset({"query"}),
            allowed_arguments=frozenset({"query"}),
            permission="read",
        ))
        self.registry.register(ToolSpec(
            name="memory.save",
            description="Write a test memory.",
            handler=lambda args: self.calls.append(("write", args)) or {"saved": True},
            required_arguments=frozenset({"content"}),
            allowed_arguments=frozenset({"content"}),
            permission="write",
        ))
        self.model = Mock()
        self.model.chat.return_value = json.dumps({
            "summary": "Find a memory and save a conclusion.",
            "steps": [
                {"tool": "memory.lookup", "arguments": {"query": "EVA"}, "reason": "Retrieve context."},
                {"tool": "memory.save", "arguments": {"content": "Conclusion"}, "reason": "Persist result."},
            ],
        })
        self.planner = ModelTaskPlanner(self.model, self.registry)
        self.supervisor = TaskSupervisor(self.planner, self.registry)

    def test_planning_does_not_execute_tools(self):
        plan = self.supervisor.plan("Research EVA memory")
        self.assertEqual(len(plan.steps), 2)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.supervisor.audit_log[-1]["status"], "planned")

    def test_supervisor_runs_read_only_then_pauses_for_approval(self):
        plan = self.supervisor.plan("Find and save a conclusion")
        result = self.supervisor.run_read_only(plan)
        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(result["completed_steps"], 1)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(result["next_step"], 1)

    def test_approved_write_step_can_be_executed_explicitly(self):
        plan = self.supervisor.plan("Find and save a conclusion")
        result = self.supervisor.execute_step(
            plan, 1, approval=ApprovalGrant("user", "approved this test action")
        )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(self.calls[0][0], "write")

    def test_invalid_model_json_is_rejected(self):
        self.model.chat.return_value = "not json"
        with self.assertRaisesRegex(ValueError, "invalid JSON"):
            self.planner.plan("Do something")

    def test_model_cannot_invent_a_tool(self):
        self.model.chat.return_value = json.dumps({
            "summary": "Run a command.",
            "steps": [{
                "tool": "os.shell",
                "arguments": {"command": "echo unsafe"},
                "reason": "Model proposed a shell command.",
            }],
        })
        with self.assertRaisesRegex(ValueError, "outside the allowlist"):
            self.planner.plan("Run a command")

    def test_model_cannot_add_unapproved_arguments(self):
        self.model.chat.return_value = json.dumps({
            "summary": "Read memory.",
            "steps": [{
                "tool": "memory.lookup",
                "arguments": {"query": "x", "shell": "true"},
                "reason": "Try to smuggle an argument.",
            }],
        })
        with self.assertRaisesRegex(ValueError, "invalid arguments"):
            self.planner.plan("Read memory")

    def test_too_many_steps_are_rejected(self):
        self.model.chat.return_value = json.dumps({
            "summary": "Too many steps.",
            "steps": [
                {"tool": "memory.lookup", "arguments": {"query": "x"}, "reason": "read"}
                for _ in range(9)
            ],
        })
        with self.assertRaisesRegex(ValueError, "at most 8"):
            self.planner.plan("Do many things")

    def test_run_stops_after_tool_error(self):
        self.registry.register(ToolSpec(
            name="memory.failure",
            description="A failing read tool.",
            handler=lambda args: (_ for _ in ()).throw(RuntimeError("failure")),
            permission="read",
        ))
        self.model.chat.return_value = json.dumps({
            "summary": "Read and then fail.",
            "steps": [
                {"tool": "memory.lookup", "arguments": {"query": "x"}, "reason": "read"},
                {"tool": "memory.failure", "arguments": {}, "reason": "test failure"},
                {"tool": "memory.lookup", "arguments": {"query": "y"}, "reason": "must not run"},
            ],
        })
        plan = self.planner.plan("Test stop on failure")
        result = self.supervisor.run_read_only(plan)
        self.assertEqual(result["status"], "error")
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(result["next_step"], 1)


class TaskJournalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "tasks.sqlite3"
        self.registry = ToolRegistry()
        self.calls = []
        self.registry.register(ToolSpec(
            name="memory.lookup",
            description="Read a test memory.",
            handler=lambda args: self.calls.append(("read", args)) or ["found"],
            required_arguments=frozenset({"query"}),
            allowed_arguments=frozenset({"query"}),
            permission="read",
        ))
        self.registry.register(ToolSpec(
            name="memory.save",
            description="Write a test memory.",
            handler=lambda args: self.calls.append(("write", args)) or {"saved": True},
            required_arguments=frozenset({"content"}),
            allowed_arguments=frozenset({"content"}),
            permission="write",
        ))
        self.model = Mock()
        self.model.chat.return_value = json.dumps({
            "summary": "Find then save.",
            "steps": [
                {"tool": "memory.lookup", "arguments": {"query": "EVA"}, "reason": "Read."},
                {"tool": "memory.save", "arguments": {"content": "result"}, "reason": "Save."},
            ],
        })
        self.planner = ModelTaskPlanner(self.model, self.registry)

    def test_plan_and_step_state_survive_new_journal_instance(self):
        journal = TaskJournal(self.path)
        supervisor = TaskSupervisor(self.planner, self.registry, journal)
        plan = supervisor.plan("Find and save")
        result = supervisor.run_read_only(plan)
        self.assertEqual(result["status"], "approval_required")

        restarted_journal = TaskJournal(self.path)
        restarted_supervisor = TaskSupervisor(self.planner, self.registry, restarted_journal)
        restored_plan = restarted_journal.load_plan(plan.task_id)
        self.assertEqual(restored_plan, plan)
        state = restarted_journal.get_state(plan.task_id)
        self.assertEqual(state["status"], "awaiting_approval")
        self.assertEqual([s["status"] for s in state["steps"]], ["ok", "approval_required"])
        self.assertEqual(len(restarted_journal.audit_events(plan.task_id)), 3)

    def test_approval_is_audited_and_task_resumes_after_restart(self):
        journal = TaskJournal(self.path)
        supervisor = TaskSupervisor(self.planner, self.registry, journal)
        plan = supervisor.plan("Find and save")
        supervisor.run_read_only(plan)

        restarted_journal = TaskJournal(self.path)
        restarted_supervisor = TaskSupervisor(self.planner, self.registry, restarted_journal)
        restored_plan = restarted_journal.load_plan(plan.task_id)
        approved = restarted_supervisor.execute_step(
            restored_plan, 1,
            approval=ApprovalGrant("user", "explicitly approved memory write"),
        )
        self.assertEqual(approved["status"], "ok")

        resumed = restarted_supervisor.resume(plan.task_id)
        self.assertEqual(resumed["status"], "completed")
        state = restarted_journal.get_state(plan.task_id)
        self.assertEqual(state["status"], "completed")
        events = restarted_journal.audit_events(plan.task_id)
        self.assertEqual(events[-1]["payload"]["approval"]["approved_by"], "user")
        self.assertEqual([s["status"] for s in state["steps"]], ["ok", "ok"])

    def test_unknown_task_is_rejected(self):
        journal = TaskJournal(self.path)
        with self.assertRaisesRegex(KeyError, "Unknown task"):
            journal.load_plan("missing")


if __name__ == "__main__":
    unittest.main()
