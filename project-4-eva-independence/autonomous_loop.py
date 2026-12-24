"""Bounded autonomous task chaining that preserves EVA's approval gates.

A completed task triggers planning of the next objective from an injected
backlog provider. Approval-required and failed tasks stop the cycle; no approval
is synthesized and no arbitrary tools are introduced.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from eva_agent import TaskSupervisor


@dataclass(frozen=True)
class AutonomousCycleResult:
    status: str
    completed_tasks: tuple[dict, ...]
    blocked_task: dict | None
    next_objective_available: bool
    stop_reason: str

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "completed_tasks": list(self.completed_tasks),
            "blocked_task": self.blocked_task,
            "next_objective_available": self.next_objective_available,
            "stop_reason": self.stop_reason,
        }


class AutonomousTaskLoop:
    """Automatically plan the next backlog item after each successful task."""

    def __init__(
        self,
        supervisor: TaskSupervisor,
        next_objective: Callable[[], str | None],
        *,
        max_tasks_per_cycle: int = 5,
    ) -> None:
        if not isinstance(supervisor, TaskSupervisor):
            raise TypeError("supervisor must be a TaskSupervisor")
        if not callable(next_objective):
            raise TypeError("next_objective must be callable")
        if type(max_tasks_per_cycle) is not int or not 1 <= max_tasks_per_cycle <= 100:
            raise ValueError("max_tasks_per_cycle must be between 1 and 100")
        self.supervisor = supervisor
        self.next_objective = next_objective
        self.max_tasks_per_cycle = max_tasks_per_cycle

    def run(self) -> AutonomousCycleResult:
        completed: list[dict] = []
        seen_objectives: set[str] = set()
        for _ in range(self.max_tasks_per_cycle):
            try:
                objective = self.next_objective()
            except Exception as exc:
                return AutonomousCycleResult(
                    "error", tuple(completed), None, False,
                    "backlog_provider_failed:" + type(exc).__name__,
                )
            if objective is None:
                return AutonomousCycleResult(
                    "idle" if not completed else "completed",
                    tuple(completed), None, False, "backlog_empty",
                )
            if not isinstance(objective, str) or not objective.strip():
                return AutonomousCycleResult(
                    "error", tuple(completed), None, False, "invalid_next_objective",
                )
            clean = objective.strip()
            key = clean.casefold()
            if key in seen_objectives:
                return AutonomousCycleResult(
                    "stopped", tuple(completed), None, True, "repeated_objective",
                )
            seen_objectives.add(key)
            try:
                plan = self.supervisor.plan(clean)
                result = self.supervisor.run_read_only(plan)
            except Exception as exc:
                return AutonomousCycleResult(
                    "error", tuple(completed),
                    {"objective": clean, "error": type(exc).__name__ + ": " + str(exc)},
                    True, "planning_or_execution_failed",
                )
            task_result = {
                "task_id": plan.task_id,
                "objective": clean,
                "summary": plan.summary,
                "status": result["status"],
                "completed_steps": result["completed_steps"],
                "results": result["results"],
            }
            if result["status"] == "completed":
                completed.append(task_result)
                continue
            return AutonomousCycleResult(
                "blocked", tuple(completed), task_result, True,
                "approval_required" if result["status"] == "approval_required" else "task_failed",
            )
        return AutonomousCycleResult(
            "cycle_limit_reached", tuple(completed), None, True,
            "max_tasks_per_cycle",
        )
