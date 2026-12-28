"""Local supervised autonomous runner for Slobodna EVA.

Defaults to the already-configured local Ollama model. It creates separate
Project 4 memory/task databases and never modifies the legacy EVA database.
External research and memory writes remain approval-gated.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit
from typing import Any, Callable

from autonomous_loop import run_autonomous_mission
from development_handoff import enqueue_handoff
from gpt_response_inbox import load_pending_responses, persist_confirmed_thread_identity
from eva_agent import (
    ApprovalGrant, ModelTaskPlanner, TaskJournal, TaskSupervisor, ToolRegistry,
    register_memory_tools,
)
from eva_core import MemoryStore, ModelClient
from provider_router import ProviderProfile, RouteRequest
from routed_model import build_routed_model_client
from research import create_free_public_research_engine, register_research_tool


DEFAULT_MODEL = "qwen2.5:0.5b"
DEFAULT_BASE_URL = "http://127.0.0.1:11434"


def _validate_local_endpoint(base_url: str) -> None:
    parsed = urlsplit(base_url)
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 11434)
    ):
        raise ValueError("Only the local Ollama endpoint on loopback is allowed")


def check_local_model_available(
    base_url: str,
    model: str,
    *,
    opener: Callable[..., Any] | None = None,
) -> None:
    """Check Ollama's local model catalogue without loading or invoking a model."""
    _validate_local_endpoint(base_url)
    open_request = opener or urllib.request.urlopen
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/tags",
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with open_request(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError(
            "Local Ollama API is unavailable at " + base_url
        ) from exc
    names = {
        item.get("name")
        for item in payload.get("models", [])
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    } if isinstance(payload, dict) else set()
    if model not in names:
        raise RuntimeError(
            "Required local model is not present: " + model
            + ". No model was downloaded or installed."
        )


def build_local_supervisor(
    *,
    memory_db: Path,
    task_db: Path,
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
):
    """Build the supervised runtime using only a configured local Ollama model."""
    _validate_local_endpoint(base_url)
    if Path(memory_db).expanduser().resolve() == Path(task_db).expanduser().resolve():
        raise ValueError("Memory and task journals must use separate database files")
    memory = MemoryStore(Path(memory_db))
    journal = TaskJournal(Path(task_db))
    profile = ProviderProfile(
        provider_id="local-ollama",
        model=model,
        capabilities=frozenset({"chat", "json", "planning", "research_review"}),
        cost="free",
        locality="local",
        available=True,
        priority=100,
    )
    routed = build_routed_model_client(
        [profile],
        {
            "local-ollama": {
                "provider": "ollama",
                "base_url": base_url,
            }
        },
        RouteRequest(
            required_capabilities=frozenset({"chat", "json"}),
            data_sensitivity="internal",
            free_only=True,
            allow_external=False,
        ),
    )
    registry = ToolRegistry()
    register_memory_tools(registry, memory)
    register_research_tool(registry, create_free_public_research_engine())
    planner = ModelTaskPlanner(routed, registry)
    return TaskSupervisor(planner, registry, journal), routed, journal



def approve_and_resume_task(
    supervisor: TaskSupervisor,
    journal: TaskJournal,
    task_id: str,
    step_index: int,
    reason: str,
) -> dict:
    """Approve exactly one pending step, then resume the same durable task."""
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("An explicit approval reason is required")
    plan = journal.load_plan(task_id)
    state = journal.get_state(task_id)
    if type(step_index) is not int or step_index < 0 or step_index >= len(plan.steps):
        raise ValueError("Approval step index is outside the task plan")
    step_state = state["steps"][step_index]
    if step_state["status"] != "approval_required":
        raise ValueError("The selected step is not waiting for approval")
    step = plan.steps[step_index]
    result = supervisor.execute_step(
        plan,
        step_index,
        approval=ApprovalGrant("user", reason.strip()),
    )
    if result["status"] != "ok":
        return {"approved_step": result, "resumed_task": None}
    resumed = supervisor.resume(task_id)
    return {"approved_step": result, "resumed_task": resumed}

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run one bounded, model-directed EVA task-continuation cycle."
    )
    parser.add_argument("--mission", required=True, help="Long-running EVA mission objective")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--max-tasks", type=int, default=10)
    parser.add_argument("--gpt-response-inbox", type=Path, default=Path.home() / ".eva" / "project4-gpt-response-inbox")
    parser.add_argument(
        "--thread-identity-state", type=Path,
        default=Path.home() / ".eva" / "project4-thread-identity.json",
        help="Provenance-checked local state for the last confirmed ChatGPT thread",
    )
    parser.add_argument(
        "--handoff-outbox", type=Path,
        default=Path.home() / ".eva" / "project4-handoff-outbox",
        help="Local durable outbox for privacy-filtered completed-task handoffs",
    )
    parser.add_argument("--approve-task-id")
    parser.add_argument("--approve-step", type=int)
    parser.add_argument("--approval-reason")
    parser.add_argument(
        "--memory-db",
        type=Path,
        default=Path.home() / ".eva" / "project4-memory.sqlite3",
    )
    parser.add_argument(
        "--task-db",
        type=Path,
        default=Path.home() / ".eva" / "project4-tasks.sqlite3",
    )
    args = parser.parse_args(argv)
    try:
        if not 1 <= args.max_tasks <= 100:
            raise ValueError("--max-tasks must be between 1 and 100")
        check_local_model_available(args.base_url, args.model)
        supervisor, routed, journal = build_local_supervisor(
            memory_db=args.memory_db,
            task_db=args.task_db,
            model=args.model,
            base_url=args.base_url,
        )
        approval_args = (
            args.approve_task_id, args.approve_step, args.approval_reason
        )
        if any(value is not None for value in approval_args):
            if any(value is None for value in approval_args):
                raise ValueError(
                    "--approve-task-id, --approve-step, and --approval-reason must be supplied together"
                )
            approval_result = approve_and_resume_task(
                supervisor, journal, args.approve_task_id,
                args.approve_step, args.approval_reason,
            )
            resumed = approval_result["resumed_task"]
            if resumed is None or resumed["status"] != "completed":
                print(json.dumps(approval_result, ensure_ascii=False, indent=2))
                return 2
        gpt_responses, gpt_response_paths = load_pending_responses(args.gpt_response_inbox)
        # The objective selector accepts only the minimal event/text context;
        # retain full verified receipts separately for provenance persistence.
        gpt_responses_for_model = [
            {"event_id": item["event_id"], "response_text": item["response_text"]}
            for item in gpt_responses
        ]
        def persist_consumed_gpt_responses():
            persist_confirmed_thread_identity(
                args.gpt_response_inbox,
                args.thread_identity_state,
                paths=gpt_response_paths,
                expected_responses=gpt_responses,
            )
        result = run_autonomous_mission(
            supervisor, routed, args.mission,
            max_tasks_per_cycle=args.max_tasks,
            journal=journal,
            on_task_completed=lambda event: enqueue_handoff(event, args.handoff_outbox),
            gpt_responses=gpt_responses_for_model,
            on_gpt_responses_consumed=persist_consumed_gpt_responses if gpt_responses else None,
        )
        output = result.to_dict()
        output["handoff_outbox"] = str(args.handoff_outbox.expanduser())
        output["thread_identity_state"] = str(args.thread_identity_state.expanduser())
        output["gpt_responses_loaded"] = len(gpt_responses)
        if any(value is not None for value in approval_args):
            output["approved_and_resumed_task"] = approval_result
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0 if result.status in {"completed", "idle", "cycle_limit_reached"} else 2
    except Exception as exc:
        print(
            json.dumps({
                "status": "error",
                "error_type": type(exc).__name__,
                "message": str(exc),
            }, ensure_ascii=False, indent=2),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
