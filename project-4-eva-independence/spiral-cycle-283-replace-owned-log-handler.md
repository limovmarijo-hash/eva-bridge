# Slobodna Eva — Spiral cycle 283: replace only the consumer-owned log handler

## Finding

Cycle 282 isolates consumer log propagation, but configure_logging() can be called again with a different destination path. The old consumer file handler then remains attached and continues writing to a stale log file. Removing arbitrary handlers would risk disrupting handlers installed by an embedding host.

## Change

Mark only the file handler created by the consumer as consumer-owned. When the configured path changes, detach and close only a previously marked consumer-owned handler. Preserve unrelated handlers, retain idempotency for repeated setup with the same path, and add a regression covering path rotation and external-handler preservation.

## Verification

Exact-head Project 4 CI compiles the consumer and runs the complete consumer unit test module on Python 3.10–3.14 and Windows.

## Safety and scope

Only consumer-owned log-handler lifecycle, its focused regression, this cycle note, and the exact-head workflow change. No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary paths and synthetic logging only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 282 (#610), not main. No merge to main.
