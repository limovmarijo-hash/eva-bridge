# Project 2 — cycle 275: reject CryptoHFTData as a cross-sequence / full-depth backfill

## Purpose

Evaluate CryptoHFTData's public Bybit Futures archive as the next free historical candidate against the unchanged cycle-272 method contract and cycle-273 feature requirements. This is a published-schema and provenance feasibility review only.

## Candidate reviewed

- Dataset landing page: https://www.cryptohftdata.com/datasets/bybit-orderbook-data
- Bybit historical overview: https://www.cryptohftdata.com/exchanges/bybit
- Bybit Futures wire-format mapping: https://www.cryptohftdata.com/docs/wire-format-bybit
- Review date: 2027-01-02.

The provider states that its Bybit Futures order-book and trade archives are free, with hourly files beginning 2025-06-28. Single files are downloadable without an account; a free API key is optional for higher-volume access. The public page describes the Bybit Futures order-book feed as 50 levels per side, not 200.

## Schema findings

The published Bybit Futures wire-format mapping and sample schemas establish:

1. **Order-book cross sequence is retained.** The normalized order-book `last_update_id` is mapped from Bybit's `data.seq`. The same rows retain the separate update-chain identifier in `final_update_id` (and `first_update_id` / `prev_final_update_id` where applicable).
2. **Trade cross sequence is discarded.** The source WebSocket trade objects contain `seq`, but the provider's published trade row schema does not include it. Its mapping notes explicitly state that it does not publish `seq`.
3. **Trade identity is transformed.** Bybit Linear trade UUIDs are replaced with a stable 64-bit FNV-derived hash. That hash is not the missing cross-sequence field and cannot be used to reconstruct it.
4. **RPI provenance is discarded.** The source trade messages contain `RPI`, but the provider's notes state that it does not publish the RPI flag and includes RPI prints as normal rows. This prevents the cycle-273 requirement to exclude RPI=1 from signed aggressive notional and report those records separately.
5. **Depth is insufficient for the preregistered OFI.** The published Bybit Futures archive is described as a 50-level-per-side feed. Cycle 272 preregistered full-depth OFI over the existing 200-level Bybit book archive; the 50-level archive is not an interchangeable 200-level replacement.
6. **Decimal representation is a positive but insufficient property.** The provider says price and quantity are preserved as strings for precision. That does not repair the missing trade `seq`, missing RPI flag, or 50-level depth limitation.
7. **Coverage remains unverified for the exact target cells.** The public page gives a history start date but this review did not independently verify every BTCUSDT/SOLUSDT hour for 2026-12-26 through 2026-12-29.

## Decision

**Reject this archive as a deterministic historical cross-sequence backfill and as a replacement input for the preregistered 200-level OFI test.** Its order-book `seq` column alone is not sufficient when the corresponding trade `seq` is absent. Do not infer the missing sequence from trade IDs, timestamps, receive order, or neighboring book events.

The archive may be evaluated separately for a clearly labelled 50-level order-book-only data-quality comparison, but that is outside the present preregistered feature contract and does not authorize changing the 200-level depth, feature definition, or RPI handling.

## Research boundary

- Keep the 2026-12-30 candidate holdout locked.
- Keep 2026-12-31 data-quality-only.
- No dataset files were downloaded in this review; only public provider documentation and schema examples were examined.
- No sequence was reconstructed; no strategy outcome, markout, fill simulation, or profitability claim was produced.
- No new dependency, paid data, account endpoint, credential, live trading, or local runtime change.
- No merge to main.

## Next admissible gate

Continue screening only sources that preserve, in the same historical records, both Bybit Linear trade and book cross-sequence identifiers, exact decimal price/quantity, RPI provenance, the preregistered 200-level book depth, and matching date/symbol coverage. If no such source is documented and independently sample-verified, retain the no-go boundary rather than weakening the contract.

Draft/unmerged; documentation-only feasibility decision, stacked directly on Project 2 cycle 274 (#861).
