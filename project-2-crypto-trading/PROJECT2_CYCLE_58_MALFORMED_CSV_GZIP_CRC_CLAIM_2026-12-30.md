# Project 2 — cycle 58: do not claim gzip CRC validation after early CSV parse failure

## Independent boundary
Cycle 57 proves that a fully consumed gzip stream with a corrupted trailer CRC raises BadGzipFile. The matcher intentionally catches a strict CSV parser error and stops consuming that trade stream. In that early-exit path, the gzip trailer may remain unread, so the report must not claim CRC validation.

## Isolated regression
- Build a gzip stream with a malformed quoted CSV row followed by additional data.
- Corrupt the gzip trailer CRC independently of the CSV payload.
- Exercise the real strict DictReader and production trade/book matcher.
- Require one CSV parse error, an incomplete trade stream, gzip_crc_checked=false, and REVIEW_REQUIRED.
- Keep the existing valid-CSV/corrupt-CRC test as separate evidence that full EOF consumption rejects the damaged trailer.

Historical/PAPER-only test addition. No strategy, book reconstruction, trade matching semantics, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft only; no merge to main.

## Verification gate
Require exact-head Python 3.10–3.14 and Windows CI, plus the existing price-match audit workflow. Confirm the new regression executes in each supported environment.
