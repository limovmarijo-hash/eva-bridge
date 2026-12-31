# Project 2 — cycle 67: exclude unsupported message types from BTC book metrics

## Independent finding

Review of the daily archive audit found that an unsupported order-book message type incremented `missing_fields` but continued through timestamp/CTS parsing, sequence checks, depth metrics, and optional clock arrays whenever it carried an otherwise BTC-shaped data object. The overall archive result remained fail-closed, but descriptive BTC book metrics could still include a non-book event.

## Isolated correction

Preserve the generic message count and message-type histogram, increment the existing schema/missing-field counter, then skip unsupported message types before data extraction or BTC-specific metrics.

## Regression

Interleave a `trade`-typed record carrying deliberately later timestamps and oversized bid/ask payloads between valid BTCUSDT snapshot/delta/snapshot messages. Assert that the unknown type remains visible in generic counts and the missing-field counter, while BTC time bounds, CTS arrays, and depth metrics include only supported BTC book events.

## Scope and safeguards

Historical/PAPER-only diagnostic correction. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Unsupported messages continue to force review-required status; this change prevents them from contaminating descriptive BTC metrics.

Draft/unmerged; stacked on Project 2 cycle 66, not main.
