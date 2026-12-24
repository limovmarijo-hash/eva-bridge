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
from eva_agent import (
    ModelTaskPlanner, TaskJournal, TaskSupervisor, ToolRegistry,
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run one bounded, model-directed EVA task-continuation cycle."
    )
    parser.add_argument("--mission", required=True, help="Long-running EVA mission objective")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--max-tasks", type=int, default=10)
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
        result = run_autonomous_mission(
            supervisor, routed, args.mission,
            max_tasks_per_cycle=args.max_tasks,
            journal=journal,
        )
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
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
