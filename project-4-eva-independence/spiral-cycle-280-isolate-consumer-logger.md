# Slobodna Eva — Spiral cycle 280: isolate consumer logging

## Finding

Cycle 279 stopped replacing process-wide logging handlers, but configure_logging() still changed the embedding process's root logger level to INFO and attached the consumer's file handler to that root logger. The consumer must not change unrelated host logging policy.

## Change

Give the activation consumer a dedicated named logger. Attach and reuse its UTF-8 diagnostic file handler there, and route consumer diagnostics through that logger. Preserve propagation to host handlers while leaving root logger level and handler configuration untouched.

Extend the regression to snapshot root logger level and handlers, verify both remain unchanged after repeated configuration, verify the consumer log is persisted, and verify only one consumer-owned file handler is attached. Cleanup removes and closes only the test-owned consumer handler and sentinel stream.

## Verification

Exact-head Project 4 CI runs the consumer unit suite on Python 3.10–3.14 and Windows. The cycle changes only consumer logging, its focused regression, this note, and the exact-head workflow.

## Safety and scope

No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary paths and synthetic logging only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 279 (#605), not main. No merge to main.
