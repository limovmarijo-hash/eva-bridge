# Project 2 — cycle 31: isolate the 30-day matrix while retaining the ETH one-day audit

Date: 2026-12-29

## Starting evidence

Cycle 30 (PR #241) independently verified the checksum-first ETHUSDT 2026-12-22 raw-trades/daily-Kline report: 8,374,557 rows, matching raw/Kline counts, and exact zero differences for base, quote, taker-buy base, taker-buy quote, and trade count.

The exact-head cycle-30 workflow was cancelled overall because its unrelated 30-day raw/Kline matrix was also started and then cancelled. The focused ETH job, five Python synthetic-test jobs, and Windows path/regression job passed. The cancelled 30-day job did not invalidate the independently inspected one-day ETH artifact.

## Isolated workflow correction

- Restrict only the expensive 30-day raw/Kline matrix to its explicit historical push-branch allowlist.
- Do not launch that 30-day matrix for routine pull requests.
- Preserve the dedicated ETHUSDT 2026-12-22 job for the cycle-30 branch and this cycle-31 verification branch.
- Leave the other independently scoped Project 2 archive jobs and their branch-specific conditions unchanged.
- Leave the reconciler, Decimal arithmetic, checksums, report format, and historical/PAPER-only scope unchanged.

## Verification gate

On this exact cycle-31 pull-request head:
- Require Python 3.10–3.14 synthetic tests and Windows path/regression tests to pass.
- Require the focused ETHUSDT real-data job to run and pass, including both official SHA-256 sidecars and the preserved JSON artifact.
- Require the unrelated 30-day matrix and its dependent summary to be skipped.
- Inspect exact-head workflow jobs and logs before claiming success.

## Safety boundary

Draft only; no merge to main. Historical/PAPER-only; no API credentials, authenticated endpoints, exchange accounts, orders, funds, live trading, paid services, new dependencies, secrets, or local Lenovo changes.
