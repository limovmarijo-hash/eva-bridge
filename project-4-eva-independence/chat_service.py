"""Small, testable service layer for the EVA desktop conversation window."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import Any

from eva_core import MemoryStore, SYSTEM_PROMPT

DEFAULT_MODEL = "qwen2.5:0.5b"
DEFAULT_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MEMORY_DB = Path.home() / ".eva" / "project4-memory.sqlite3"


def validate_local_ollama_url(base_url: str) -> str:
    """Accept only the local Ollama endpoint; never route chat to an unknown host."""
    from urllib.parse import urlsplit

    parsed = urlsplit(base_url)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 11434)
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("EVA desktop chat accepts only local Ollama at port 11434")
    return base_url.rstrip("/")


def model_is_available(base_url: str, model: str, *, opener=None) -> bool:
    """Read the local Ollama catalogue without loading or invoking a model."""
    base_url = validate_local_ollama_url(base_url)
    open_request = opener or urllib.request.urlopen
    request = urllib.request.Request(
        base_url + "/api/tags",
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with open_request(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception:
        return False
    models = payload.get("models", []) if isinstance(payload, dict) else []
    return any(
        isinstance(item, dict) and item.get("name") == model
        for item in models
    )


def build_chat_messages(
    store: MemoryStore,
    session_id: str,
    *,
    history_limit: int = 12,
    memory_limit: int = 6,
) -> list[dict[str, str]]:
    """Build the same memory-aware message shape used by EVA's core CLI."""
    history = store.recent_messages(session_id, limit=history_limit)
    latest_user_text = next(
        (item["content"] for item in reversed(history) if item["role"] == "user"),
        "",
    )
    memories = store.recall(latest_user_text, limit=memory_limit)
    memory_text = "\n".join(
        f"- [{item['category']}] {item['content']}" for item in memories
    )
    system = SYSTEM_PROMPT + "\n\nRelevant stored memories:\n" + (
        memory_text or "(none found)"
    )
    return [{"role": "system", "content": system}, *history]
