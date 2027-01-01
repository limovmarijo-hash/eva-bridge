# Project 2 — cycle 56: report archive CRC only after actual EOF

## Independent finding
The cycle-55 parser returns immediately for a malformed CSV header. The malformed-row iterator also catches csv.Error and terminates before consuming the remaining compressed stream. Nevertheless, the audit unconditionally reported gzip_crc_checked=true after the parser returned. Gzip CRC/trailer validation occurs only when the decompressor reaches EOF. The book ZIP member likewise must reach EOF before its CRC can be claimed.

## Isolated correction
- Track actual end-of-stream separately for the trade and order-book readers.
- Set gzip_crc_checked only after the trade reader reaches EOF without a CSV parse interruption.
- Set zip_crc_checked only after the order-book member reader reaches EOF.
- Preserve REVIEW_REQUIRED for malformed headers/rows; do not silently drain or reinterpret malformed CSV data as valid.
- Surface the integrity flags in the run_audit report from the parser's verified EOF state.

## Regression contract
- Fully valid streams report both CRC flags true.
- A malformed trade data row reports gzip_crc_checked=false while a fully consumed book stream may still report zip_crc_checked=true.
- A malformed trade header reports both CRC flags false because neither stream was fully consumed.
- Existing row/header parse counters and REVIEW_REQUIRED behavior remain unchanged.

Historical/PAPER-only metadata correctness. No strategy, book reconstruction, trade matching semantics, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft only; no merge to main.

## Verification gate
Require exact-head Python 3.10–3.14 and Windows CI. Re-run the historical BTCUSDT archive audit where available; do not claim an archive CRC check unless the corresponding stream reached EOF.
