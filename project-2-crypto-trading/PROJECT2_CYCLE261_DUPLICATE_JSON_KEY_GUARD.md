# Project 2 — cycle 261: reject duplicate JSON object keys during Linear replay

## Finding
The cycle-260 JSONL replay uses Python's default JSON object construction. That parser silently keeps the last value when an object repeats a key. This includes nested event data and keys whose different JSON spellings decode to the same Unicode string. An archive event could therefore carry ambiguous topic, symbol, update ID, sequence, or book fields while still passing downstream validation.

## Change
The replay parser now uses an object-pairs hook that rejects duplicate decoded keys at every object depth. Duplicate-key failures receive a distinct line-numbered `ReplayAuditError` and counter, and the final archive gate requires that counter to remain zero. The guard does not change Decimal book semantics, archive selection, or output contents.

## Regression coverage
Adds tests for duplicate top-level keys, duplicate nested keys, and escaped-key aliases (for example, a literal key and its Unicode escape resolving to the same key). Existing replay success, malformed JSON, non-object, unknown-event, and delta-before-snapshot cases remain covered.

## Safety and verification
Historical/PAPER only. No holdout access, trading, credentials, paid data, new dependencies, market-data retention, or local runtime changes. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. This is parser-integrity hardening, not a market result or profitability claim. Draft/unmerged; stacked on Project 2 cycle 260 (#822); no merge to main.

Dedicated exact-head CI compiles Project 2 and runs the full regression suite on Windows and Ubuntu with Python 3.10–3.14. Do not mark verified until all ten jobs pass on the final head.
