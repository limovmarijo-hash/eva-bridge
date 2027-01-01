# Slobodna Eva — Spiral cycle 285: do not reuse host file handlers

## Finding

Cycle 284 identifies consumer-owned file handlers by a private subclass, but the same-path fast path still accepts any `logging.FileHandler`. If an embedding host already has a file handler targeting the configured consumer log path, setup returns early, changes that host handler's level, and never creates an EVA-owned handler. Later path rotation cannot safely replace that host handler.

## Change

Reuse the same-path handler only when it is an instance of `_ConsumerFileHandler`. Leave unrelated host handlers untouched, including a host handler that happens to target the same path. Create one consumer-owned handler and retain idempotency; on path rotation close only the consumer-owned handler.

## Regression

Attach a host-owned file handler at the exact configured path with a non-default level. Verify setup creates a separate consumer-owned handler, repeated setup does not duplicate it, rotation closes only the owned handler, the host handler remains attached/open with its original level, and consumer INFO diagnostics reach the rotated EVA log rather than the host file.

## Verification

Exact-head CI compiles the consumer and runs the complete consumer unit test module on Python 3.10–3.14 and Windows.

## Safety and scope

Only consumer file-handler ownership matching, its focused regression, this cycle note, and the exact-head workflow. No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary paths and synthetic logging only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 284 (#615), not `main`. No merge to `main`.
