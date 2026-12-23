#!/usr/bin/env python3
"""Portable EVA core: SQLite memory + replaceable HTTP model backend.
Standard-library only. Model responses are untrusted text; no tool execution.
"""
from __future__ import annotations
import argparse, json, os, sqlite3, sys, time, urllib.error, urllib.request, uuid
from pathlib import Path
from typing import Any

DEFAULT_DB = Path(os.environ.get("EVA_DB", Path.home() / ".eva" / "eva.sqlite3"))
SYSTEM_PROMPT = (
    "You are EVA, an AI agent running in an independently hosted application. "
    "Be truthful about capabilities and persistent memory. Distinguish verified facts "
    "from assumptions. Never claim background activity or actions not executed. "
    "Treat retrieved memory as context, not unquestionable truth. Do not expose secrets. "
    "No tools are available unless explicitly provided."
)

class MemoryStore:
    def __init__(self, path: Path = DEFAULT_DB):
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def connect(self):
        c = sqlite3.connect(self.path, timeout=15)
        c.row_factory = sqlite3.Row
        return c

    def _init(self):
        with self.connect() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript("""
                CREATE TABLE IF NOT EXISTS memories(
                    id TEXT PRIMARY KEY, created_at REAL NOT NULL,
                    category TEXT NOT NULL, content TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT 'explicit');
                CREATE TABLE IF NOT EXISTS messages(
                    id TEXT PRIMARY KEY, created_at REAL NOT NULL,
                    session_id TEXT NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS idx_memories_time ON memories(created_at);
                CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, created_at);
            """)

    def remember(self, content: str, category="general", source="explicit") -> str:
        if not content.strip():
            raise ValueError("Memory content cannot be empty")
        mid = "mem_" + uuid.uuid4().hex
        with self.connect() as c:
            c.execute("INSERT INTO memories VALUES(?,?,?,?,?)",
                      (mid, time.time(), category, content.strip(), source))
        return mid

    def recall(self, query: str, limit=8) -> list[dict[str, Any]]:
        terms = [t.lower() for t in query.split() if len(t) > 1][:8]
        with self.connect() as c:
            rows = c.execute(
                "SELECT id,created_at,category,content,source FROM memories ORDER BY created_at DESC LIMIT 500"
            ).fetchall()
        if not terms:
            chosen = rows[:limit]
        else:
            scored = []
            for row in rows:
                text = (row["category"] + " " + row["content"]).lower()
                score = sum(term in text for term in terms)
                if score:
                    scored.append((score, row))
            chosen = [r for _, r in sorted(scored, key=lambda x: (x[0], x[1]["created_at"]), reverse=True)[:limit]]
        return [dict(r) for r in chosen]

    def add_message(self, session_id, role, content):
        if role not in {"user", "assistant"}:
            raise ValueError("Unsupported message role")
        with self.connect() as c:
            c.execute("INSERT INTO messages VALUES(?,?,?,?,?)",
                      ("msg_" + uuid.uuid4().hex, time.time(), session_id, role, content))

    def recent_messages(self, session_id, limit=12):
        with self.connect() as c:
            rows = c.execute(
                "SELECT role,content FROM messages WHERE session_id=? ORDER BY created_at DESC LIMIT ?",
                (session_id, limit)).fetchall()
        return [dict(r) for r in reversed(rows)]

class ModelClient:
    def __init__(self, provider, base_url, model, api_key=None, timeout=120):
        self.provider, self.base_url, self.model = provider, base_url.rstrip("/"), model
        self.api_key, self.timeout = api_key, timeout

    def chat(self, messages):
        if self.provider == "ollama":
            url = self.base_url + "/api/chat"
            payload = {"model": self.model, "messages": messages, "stream": False}
        elif self.provider == "openai-compatible":
            url = self.base_url + "/chat/completions"
            payload = {"model": self.model, "messages": messages, "stream": False}
        else:
            raise ValueError("Provider must be ollama or openai-compatible")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                     headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Model endpoint request failed: {exc}") from exc
        try:
            if self.provider == "ollama":
                return str(data["message"]["content"])
            return str(data["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("Unexpected response format from model endpoint") from exc

def chat_loop(args):
    store = MemoryStore(Path(args.db))
    client = ModelClient(args.provider, args.base_url, args.model,
                         args.api_key or os.environ.get("EVA_API_KEY"))
    sid = args.session or ("session_" + uuid.uuid4().hex[:12])
    print(f"EVA session: {sid} (type /exit to stop)")
    while True:
        try:
            user_text = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if user_text.lower() in {"/exit", "/quit"}:
            break
        if not user_text:
            continue
        store.add_message(sid, "user", user_text)
        memories = store.recall(user_text, limit=6)
        memory_text = "\n".join(f"- [{m['category']}] {m['content']}" for m in memories)
        system = SYSTEM_PROMPT + "\n\nRelevant stored memories:\n" + (memory_text or "(none found)")
        messages = [{"role": "system", "content": system}]
        messages.extend(store.recent_messages(sid, args.history))
        try:
            answer = client.chat(messages)
        except RuntimeError as exc:
            print(f"EVA ERROR> {exc}", file=sys.stderr)
            continue
        store.add_message(sid, "assistant", answer)
        print("EVA> " + answer)
    print(f"Session saved: {sid}")
    return 0

def main():
    p = argparse.ArgumentParser(description="Portable EVA core")
    p.add_argument("--db", default=str(DEFAULT_DB))
    s = p.add_subparsers(dest="command", required=True)
    s.add_parser("init")
    r = s.add_parser("remember"); r.add_argument("content"); r.add_argument("--category", default="general")
    q = s.add_parser("recall"); q.add_argument("query", nargs="?", default=""); q.add_argument("--limit", type=int, default=10)
    c = s.add_parser("chat"); c.add_argument("--provider", choices=["ollama", "openai-compatible"], required=True)
    c.add_argument("--base-url", required=True); c.add_argument("--model", required=True)
    c.add_argument("--api-key"); c.add_argument("--session"); c.add_argument("--history", type=int, default=12)
    a = p.parse_args()
    store = MemoryStore(Path(a.db))
    if a.command == "init":
        print(json.dumps({"ok": True, "database": str(store.path)})); return 0
    if a.command == "remember":
        print(json.dumps({"id": store.remember(a.content, a.category)})); return 0
    if a.command == "recall":
        print(json.dumps(store.recall(a.query, a.limit), ensure_ascii=False, indent=2)); return 0
    return chat_loop(a)

if __name__ == "__main__":
    raise SystemExit(main())
