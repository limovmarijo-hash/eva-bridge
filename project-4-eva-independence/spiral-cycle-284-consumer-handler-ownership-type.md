# Slobodna Eva — Spiral cycle 284: identify owned handlers by type

## Finding

Cycle 283 uses a dynamically assigned `_eva_consumer_owned` attribute to identify the consumer's file handler. An embedding host can legitimately use the same attribute name on its own `logging.FileHandler`; a path rotation would then incorrectly detach and close that host-owned handler.

## Change

Introduce a private `_ConsumerFileHandler` subclass and use its concrete type as the ownership boundary. Do not rely on a duck-typed attribute. Preserve path idempotency, consumer handler rotation, unrelated stream/file handlers, and existing logger propagation behavior. Add a regression that deliberately gives a host-owned file handler the former marker attribute and proves it remains attached and open after rotation.

## Verification

Exact-head CI compiles the consumer and runs the complete consumer unit test module on Python 3.10–3.14 and Windows.

## Safety and scope

Only consumer file-handler ownership identification, its focused regression, this cycle note, and the exact-head workflow. No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary paths and synthetic logging only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 283 (#612), not `main`. No merge to `main`.
