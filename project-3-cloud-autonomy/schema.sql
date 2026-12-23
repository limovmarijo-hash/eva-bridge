-- EVA Project 3 / D1 schema v0.1
-- Apply only after the account's free plan and billing safeguards are verified.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  priority INTEGER NOT NULL DEFAULT 50 CHECK(priority BETWEEN 1 AND 100),
  status TEXT NOT NULL DEFAULT 'pending'
    CHECK(status IN ('pending', 'active', 'done', 'blocked')),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cycles (
  id TEXT PRIMARY KEY,
  trigger_key TEXT NOT NULL UNIQUE,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  status TEXT NOT NULL
    CHECK(status IN ('running', 'completed', 'blocked', 'quota_stop', 'invalid_output')),
  task_id TEXT,
  model_id TEXT NOT NULL,
  model_called INTEGER NOT NULL DEFAULT 0 CHECK(model_called IN (0, 1)),
  summary TEXT NOT NULL DEFAULT '',
  error_code TEXT,
  FOREIGN KEY(task_id) REFERENCES tasks(id)
);

CREATE TABLE IF NOT EXISTS memory (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  cycle_id TEXT NOT NULL,
  content TEXT NOT NULL,
  FOREIGN KEY(cycle_id) REFERENCES cycles(id)
);

CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  cycle_id TEXT,
  event_type TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '',
  FOREIGN KEY(cycle_id) REFERENCES cycles(id)
);

CREATE INDEX IF NOT EXISTS idx_tasks_status_priority
  ON tasks(status, priority DESC, created_at ASC);
CREATE INDEX IF NOT EXISTS idx_cycles_started_at
  ON cycles(started_at);
CREATE INDEX IF NOT EXISTS idx_memory_created_at
  ON memory(created_at);

INSERT OR IGNORE INTO meta(key, value, updated_at)
VALUES
('runtime_state', 'READY', strftime('%Y-%m-%dT%H:%M:%fZ','now')),
('chain_state', 'IDLE', strftime('%Y-%m-%dT%H:%M:%fZ','now'));

INSERT OR IGNORE INTO tasks
(id, title, description, priority, status, created_at, updated_at)
VALUES
('p3-audit-free-tier', 'Verify free-tier constraints', 'Maintain a documented, fail-closed inventory of runtime, model and database quotas. No account changes or deployment.', 100, 'pending', strftime('%Y-%m-%dT%H:%M:%fZ','now'), strftime('%Y-%m-%dT%H:%M:%fZ','now')),
('p3-test-continuity', 'Test durable cycle continuity', 'Design and validate idempotent cycles, durable memory and recovery behavior using local tests only.', 90, 'pending', strftime('%Y-%m-%dT%H:%M:%fZ','now'), strftime('%Y-%m-%dT%H:%M:%fZ','now')),
('p3-review-safety', 'Review zero-cost safety guards', 'Inspect quota stop, malformed output rejection and absence of external side effects.', 80, 'pending', strftime('%Y-%m-%dT%H:%M:%fZ','now'), strftime('%Y-%m-%dT%H:%M:%fZ','now'));
