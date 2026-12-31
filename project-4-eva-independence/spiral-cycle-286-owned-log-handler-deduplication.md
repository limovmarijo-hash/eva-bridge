# Slobodna Eva — Spiral cycle 286: deduplicate owned log handlers

## Finding

Cycle 285 preserves host-owned handlers, but the same-path fast path returns as soon as it finds one live consumer-owned handler. If duplicate consumer-owned handlers already exist for that path, the extras remain attached and every log record is written more than once. A closed consumer-owned handler can also be mistaken for a reusable same-path handler.

## Change

Collect live consumer-owned handlers for the configured path. Reuse exactly one, detach and close any duplicate owned handlers, and discard closed or path-mismatched owned handlers before creating a replacement. Never detach, close, or change host-owned handlers.

## Regression

Pre-attach two consumer-owned handlers for the same path. Configuration must retain the first, close and detach the duplicate, and write one log record exactly once. Existing same-path host-handler preservation and path-rotation regressions remain in the full test suite.

## Verification

Exact-head CI compiles the consumer and runs the complete consumer unit test module on Python 3.10–3.14 and Windows.

## Safety and scope

Only consumer-owned logging lifecycle, its focused regression, this cycle note, and the exact-head workflow. No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary paths and synthetic logging only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 285 (#616), not `main`. No merge to `main`.
