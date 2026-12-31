# Slobodna Eva — Spiral cycle 281: restore logger test state

## Finding

Cycle 280's consumer-logger regression verifies that consumer logging does not mutate the host root logger. The test configures the module-level named logger to INFO but previously left that process-global logger level changed after cleanup. This can leak state into later tests or embedding code.

## Change

Snapshot the consumer logger's prior level before configuration and restore it in the test's finally block, alongside the existing cleanup of only the test-owned file handler and sentinel stream. No production behavior changes.

## Verification

Exact-head Project 4 CI runs the consumer unit suite on Python 3.10–3.14 and Windows. The cycle changes only the focused test, this note, and the exact-head workflow.

## Safety and scope

No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary paths and synthetic logging only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 280 (#606), not main. No merge to main.
