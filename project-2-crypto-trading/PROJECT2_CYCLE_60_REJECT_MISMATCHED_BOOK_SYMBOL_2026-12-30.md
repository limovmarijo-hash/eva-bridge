# Project 2 — cycle 60: reject unidentified or mismatched book symbols

## Independent finding

The Bybit BTCUSDT book reader counted a symbol mismatch (or missing symbol) but continued parsing and returned the event to the replay loop. Consequently, an ETHUSDT or unidentified event could mutate the BTCUSDT order book before a later BTC snapshot or trade comparison. Marking the final audit as REVIEW_REQUIRED is not sufficient if contaminated state has already affected intermediate trade observations.

## Isolated correction

After recording the mismatch/missing-symbol metric, skip the event before timestamp, sequence, or book-state processing. Only events explicitly identifying BTCUSDT may enter this BTC replay. Preserve the existing counters and fail-closed overall audit status.

## Regression coverage

- Inject an ETHUSDT delta with a deliberately crossed/contaminating ask into a BTCUSDT snapshot/delta/snapshot stream.
- Inject a delta with no symbol.
- Verify neither event is applied, the valid BTC stream still reconstructs and matches its final snapshot, and the audit remains REVIEW_REQUIRED because malformed/mismatched input was observed.

## Scope and exclusions

Historical/PAPER-only diagnostic correction. No strategy, order placement, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft/unmerged only; no merge to main.

## Verification gate

Run exact-head matching tests on Python 3.10–3.14 and Windows. Confirm the new regressions fail on the prior implementation and pass after the correction. Repeat the historical archive audit if the CI time budget permits; report artifact integrity and data counts separately from the unit-test result.
