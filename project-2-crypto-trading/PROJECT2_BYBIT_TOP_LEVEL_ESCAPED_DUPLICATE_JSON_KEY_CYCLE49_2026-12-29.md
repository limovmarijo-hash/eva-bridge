# Project 2 — escaped-equivalent top-level JSON key regression (cycle 49)

Test-only follow-up to cycle 48. JSON escape decoding makes the literal top-level member name `type` and the escaped spelling `\u0074ype` equivalent. This regression injects both spellings into one Bybit order-book event and requires the duplicate-key hook to reject the whole event before it can affect the reconstructed book.

The test preserves the preceding valid final-snapshot reconciliation, counts exactly one parse error, and keeps the overall audit fail-closed as `REVIEW_REQUIRED`. Production code is unchanged.

Historical/PAPER data-quality only. No live trading, credentials, paid data, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.
