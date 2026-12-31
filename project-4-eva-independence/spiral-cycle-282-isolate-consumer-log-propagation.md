# Slobodna Eva — Spiral cycle 282: isolate consumer log propagation

## Finding

Cycle 280 moved consumer diagnostics to a dedicated named logger, but Python loggers propagate to their ancestors by default. The consumer's records could therefore still reach handlers installed by the embedding host's root logger, despite the consumer owning its file handler.

## Change

Disable propagation on the dedicated consumer logger. Extend the logging regression to prove that a consumer status record is persisted to the consumer log but does not appear in a sentinel root-handler stream. Snapshot and restore the logger's prior propagation setting during test cleanup.

## Verification

Exact-head Project 4 CI runs consumer compilation and the complete consumer unit test module on Python 3.10–3.14 and Windows.

## Safety and scope

Only consumer logger isolation, its focused regression, this cycle note, and the exact-head workflow change. No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary paths and synthetic logging only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 281 (#607), not main. No merge to main.
