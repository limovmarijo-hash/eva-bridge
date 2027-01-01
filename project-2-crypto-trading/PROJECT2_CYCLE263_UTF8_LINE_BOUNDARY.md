# Project 2 — cycle 263: pin UTF-8 line counting across blank CRLF records

## Finding
Cycle 262 establishes fail-closed decoding of the binary JSONL stream and exact line attribution for a malformed UTF-8 record. The regression should also pin line counting when valid records are separated by an empty CRLF record and the invalid sequence is truncated across a multibyte UTF-8 code point.

## Regression
A binary stream contains one valid snapshot, an empty CRLF line, then a truncated UTF-8 sequence on line 3. Replay must reject it as `invalid_utf8_at_line:3`. This protects physical JSONL line attribution across blank records and Windows-style line endings.

## Scope
Test-only; production replay logic, Decimal book behavior, archive selection, report scope, and data acquisition are unchanged. Historical/PAPER only. No holdout access, trading, credentials, paid data, new dependencies, market-data retention, or local runtime changes. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only.

## Verification
Dedicated exact-head CI compiles Project 2 and runs the complete regression suite on Windows and Ubuntu with Python 3.10–3.14. Do not mark verified until all ten jobs pass on the final head. Draft/unmerged; stacked directly on Project 2 cycle 262 (#824). No merge to main.
