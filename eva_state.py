#!/usr/bin/env python3
"""SQLite-backed task queue with lease-token ownership.

A worker may complete/block a task only while it owns the current, unexpired
claim. Every claim has a fresh unpredictable token; stale workers cannot
mutate a task after lease expiry or reclaim.
"""
import argparse
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path

DB = Path(os.environ.get("EVA_STATE_DB", Path.home() / "eva" / "state" / "eva_continuity.sqlite3"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks(
 id TEXT PRIMARY KEY, title TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 50,
 status TEXT NOT NULL DEFAULT 'queued', next_action TEXT, result TEXT, evidence TEXT,
 depends_on TEXT, lease_until REAL, claim_token TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS cycles(
 id TEXT PRIMARY KEY, started_at REAL NOT NULL, finished_at REAL, task_id TEXT,
 status TEXT NOT NULL, claim_token TEXT
);
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, kind TEXT NOT NULL,
 task_id TEXT, cycle_id TEXT, data TEXT NOT NULL
);
"""


def conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=20, isolation_level="DEFERRED")
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(SCHEMA)
    # Backward-compatible migration for databases created by earlier EVA versions.
    task_cols = {r[1] for r in c.execute("PRAGMA table_info(tasks)")}
    cycle_cols = {r[1] for r in c.execute("PRAGMA table_info(cycles)")}
    if "claim_token" not in task_cols:
        c.execute("ALTER TABLE tasks ADD COLUMN claim_token TEXT")
    if "claim_token" not in cycle_cols:
        c.execute("ALTER TABLE cycles ADD COLUMN claim_token TEXT")
    return c


def emit(c, kind, task_id=None, cycle_id=None, data=None):
    c.execute(
        "INSERT INTO events(ts,kind,task_id,cycle_id,data) VALUES(?,?,?,?,?)",
        (time.time(), kind, task_id, cycle_id,
         json.dumps(data or {}, ensure_ascii=False, sort_keys=True))
    )


def init(a):
    with conn() as c:
        emit(c, "store_initialized", data={"db": str(DB)})
    print(json.dumps({"ok": True, "db": str(DB)}))


def add(a):
    now = time.time()
    task_id = "task_" + secrets.token_hex(6)
    with conn() as c:
        c.execute(
            """INSERT INTO tasks(id,title,priority,next_action,depends_on,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?)""",
            (task_id, a.title, a.priority, a.next_action, a.depends_on or None, now, now)
        )
        emit(c, "task_added", task_id, data={"title": a.title, "priority": a.priority})
    print(json.dumps({"task_id": task_id, "status": "queued"}, ensure_ascii=False))


def wake(a):
    if a.lease <= 0:
        raise SystemExit("ERROR: lease must be greater than zero minutes")
    now = time.time()
    with conn() as c:
        # Serialize recovery + claim so two workers cannot claim the same row.
        c.execute("BEGIN IMMEDIATE")
        expired = c.execute(
            "SELECT id,claim_token FROM tasks WHERE status='running' AND lease_until IS NOT NULL AND lease_until<=?",
            (now,)
        ).fetchall()
        for old in expired:
            c.execute(
                """UPDATE cycles SET status='expired',finished_at=?
                   WHERE task_id=? AND claim_token=? AND status='running'""",
                (now, old["id"], old["claim_token"])
            )
            c.execute(
                """UPDATE tasks SET status='queued',lease_until=NULL,claim_token=NULL,updated_at=?
                   WHERE id=? AND status='running' AND claim_token=?""",
                (now, old["id"], old["claim_token"])
            )
            emit(c, "lease_expired", old["id"], data={"old_claim_token_invalidated": True})

        row = c.execute("""
            SELECT t.* FROM tasks t
            WHERE t.status='queued'
              AND (t.depends_on IS NULL OR t.depends_on=''
                   OR EXISTS(SELECT 1 FROM tasks d WHERE d.id=t.depends_on AND d.status='completed'))
            ORDER BY t.priority DESC, t.created_at ASC LIMIT 1
        """).fetchone()
        if row is None:
            result = {"task": None}
        else:
            cycle_id = "cycle_" + secrets.token_hex(6)
            claim_token = secrets.token_urlsafe(32)
            lease_until = now + a.lease * 60
            cur = c.execute(
                """UPDATE tasks SET status='running',lease_until=?,claim_token=?,updated_at=?
                   WHERE id=? AND status='queued'""",
                (lease_until, claim_token, now, row["id"])
            )
            if cur.rowcount != 1:
                raise RuntimeError("task claim lost despite serialized transaction")
            c.execute(
                "INSERT INTO cycles(id,started_at,task_id,status,claim_token) VALUES(?,?,?,'running',?)",
                (cycle_id, now, row["id"], claim_token)
            )
            emit(c, "task_woken", row["id"], cycle_id, {"lease_until": lease_until})
            result = {
                "task_id": row["id"], "title": row["title"], "next_action": row["next_action"],
                "cycle_id": cycle_id, "claim_token": claim_token, "lease_until": lease_until
            }
    print(json.dumps(result, ensure_ascii=False))


def finish(a, status, result_text, event_kind):
    now = time.time()
    with conn() as c:
        c.execute("BEGIN IMMEDIATE")
        row = c.execute(
            """SELECT id FROM tasks
               WHERE id=? AND status='running' AND claim_token=? AND lease_until>?""",
            (a.task_id, a.claim_token, now)
        ).fetchone()
        if row is None:
            raise SystemExit("ERROR: claim token invalid, lease expired, or task not owned by caller")
        if status == "completed":
            c.execute(
                """UPDATE tasks SET status='completed',result=?,evidence=?,lease_until=NULL,
                   claim_token=NULL,updated_at=? WHERE id=? AND claim_token=?""",
                (a.result, a.evidence, now, a.task_id, a.claim_token)
            )
            data = {"result": a.result, "evidence": a.evidence}
        else:
            c.execute(
                """UPDATE tasks SET status='blocked',result=?,lease_until=NULL,claim_token=NULL,
                   updated_at=? WHERE id=? AND claim_token=?""",
                (a.reason, now, a.task_id, a.claim_token)
            )
            data = {"reason": a.reason}
        cur = c.execute(
            """UPDATE cycles SET status=?,finished_at=?
               WHERE task_id=? AND claim_token=? AND status='running'""",
            (status, now, a.task_id, a.claim_token)
        )
        if cur.rowcount != 1:
            raise RuntimeError("active cycle not found for current claim")
        cycle = c.execute(
            "SELECT id FROM cycles WHERE task_id=? AND claim_token=?",
            (a.task_id, a.claim_token)
        ).fetchone()
        emit(c, event_kind, a.task_id, cycle["id"], data)
    print(json.dumps({"task_id": a.task_id, "status": status}))


def complete(a):
    finish(a, "completed", a.result, "task_completed")


def block(a):
    finish(a, "blocked", a.reason, "task_blocked")


def listing(a):
    with conn() as c:
        rows = [dict(r) for r in c.execute(
            """SELECT id,title,status,priority,next_action,depends_on,lease_until,updated_at
               FROM tasks ORDER BY priority DESC,created_at"""
        )]
    print(json.dumps(rows, ensure_ascii=False))


def history(a):
    with conn() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT id,ts,kind,task_id,cycle_id,data FROM events ORDER BY id DESC LIMIT ?",
            (a.limit,)
        )]
    print(json.dumps(rows, ensure_ascii=False))


def verify(a):
    with conn() as c:
        integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
        missing = [r[0] for r in c.execute("""
            SELECT t.id FROM tasks t
            WHERE t.depends_on IS NOT NULL AND t.depends_on!=''
              AND NOT EXISTS(SELECT 1 FROM tasks d WHERE d.id=t.depends_on)
        """)]
        orphan_running = [r[0] for r in c.execute("""
            SELECT t.id FROM tasks t
            WHERE t.status='running' AND
              (t.claim_token IS NULL OR NOT EXISTS(
                SELECT 1 FROM cycles c WHERE c.task_id=t.id
                  AND c.claim_token=t.claim_token AND c.status='running'))
        """)]
        result = {
            "integrity": integrity, "missing_dependencies": missing,
            "orphan_running_tasks": orphan_running,
            "ok": integrity == "ok" and not missing and not orphan_running
        }
    print(json.dumps(result))
    if not result["ok"]:
        raise SystemExit(1)


p = argparse.ArgumentParser(description="EVA local continuity task store")
p.add_argument("--db", help="SQLite database path (or set EVA_STATE_DB)")
s = p.add_subparsers(dest="cmd", required=True)
q = s.add_parser("init"); q.set_defaults(fn=init)
q = s.add_parser("add"); q.add_argument("title"); q.add_argument("--priority", type=int, default=50); q.add_argument("--next-action", default=""); q.add_argument("--depends-on", default=""); q.set_defaults(fn=add)
q = s.add_parser("wake"); q.add_argument("--lease", type=float, default=30); q.set_defaults(fn=wake)
q = s.add_parser("complete"); q.add_argument("task_id"); q.add_argument("--claim-token", required=True); q.add_argument("--result", default=""); q.add_argument("--evidence", default=""); q.set_defaults(fn=complete)
q = s.add_parser("block"); q.add_argument("task_id"); q.add_argument("--claim-token", required=True); q.add_argument("--reason", required=True); q.set_defaults(fn=block)
q = s.add_parser("list"); q.set_defaults(fn=listing)
q = s.add_parser("history"); q.add_argument("--limit", type=int, default=20); q.set_defaults(fn=history)
q = s.add_parser("verify"); q.set_defaults(fn=verify)
a = p.parse_args()
if a.db:
    DB = Path(a.db).expanduser()
a.fn(a)
