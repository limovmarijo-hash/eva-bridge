# Project 2 — cycle 262: normalize invalid UTF-8 during Linear JSONL replay

## Finding
Cycle 261 rejects duplicate JSON object keys after decoding. The archive replay wraps the ZIP member in a strict UTF-8 TextIOWrapper, but decoding can fail while the iterator fetches the next line, before the existing per-line JSON parser exception handler runs. The failure is fail-closed but escapes the replay's line-numbered ReplayAuditError contract.

## Change
The JSONL line iterator now catches UnicodeDecodeError at the stream boundary and raises a distinct invalid_utf8_at_line error for the next unread line. JSON syntax errors and duplicate-key handling remain separate and unchanged. Decimal book semantics, archive selection, and report contents are unchanged.

## Regression coverage
Adds a stream iterator that yields one valid snapshot and then raises a real UnicodeDecodeError. The replay must reject it as invalid_utf8_at_line:2. Existing replay, malformed JSON, duplicate-key, and fail-closed tests remain in the full suite.

## Safety and verification
Historical/PAPER only. No holdout access, trading, credentials, paid data, new dependencies, market-data retention, or local runtime changes. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. This is input-integrity hardening, not a market result or profitability claim. Draft/unmerged; stacked on Project 2 cycle 261 (#823); no merge to main.

Dedicated exact-head CI compiles Project 2 and runs the full regression suite on Windows and Ubuntu with Python 3.10–3.14. Do not mark verified until all ten jobs pass on the final head.
