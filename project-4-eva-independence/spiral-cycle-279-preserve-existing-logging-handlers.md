# Slobodna Eva — Spiral cycle 279: preserve existing logging handlers

## Finding

A source audit found that the consumer's `configure_logging()` used `logging.basicConfig(force=True)`. That can remove and close handlers installed by the embedding process, although the consumer only needs to add its own persistent diagnostic file.

## Change

Attach one UTF-8 file handler to the root logger without replacing existing handlers. Reuse an existing file handler for the same resolved path to avoid duplicates. Preserve the existing INFO-level diagnostic behavior.

Add a regression that installs a sentinel stream handler, verifies it remains attached and open, checks that the consumer log is written, and confirms repeated configuration does not add duplicate file handlers. Test cleanup closes only the temporary file handler and its own sentinel.

## Verification

Exact-head Project 4 CI runs the consumer unit suite on Python 3.10–3.14 and Windows. This cycle is isolated to logging setup, its focused regression, this note, and the exact-head workflow.

## Safety and scope

No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary paths and synthetic logging only.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 278 (#604), not `main`. No merge to `main`.
