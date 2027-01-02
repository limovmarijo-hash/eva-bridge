# Project 2 — cycle 278: audit Bybit SBE RPI provenance and access gate

## Question

Cycle 277 rejected prospective capture through the ordinary public JSON trade stream because its `RPI` field is explicitly deprecated. This cycle checks whether Bybit's official SBE market-data channel provides a usable alternative under the existing free/public-data and preregistered feature contract.

## Official-schema findings

The official SBE Public Trade documentation defines `PublicTradeEvent` with exact integer price/size mantissas plus decimal exponents, a trade cross-sequence `seq`, taker side, trade ID, and an `isRPI` boolean. However, that same official field reference explicitly marks `isRPI` as **Deprecated**. Changing transport from JSON to SBE therefore does not restore dependable, non-deprecated RPI provenance.

The official SBE Basic Information page says SBE feeds are available only through the Market Maker WebSocket (MMWS) / Primary WS infrastructure. Bybit's MMWS integration page describes MMWS as a dedicated path for market makers and institutional clients and states that clients at Pro 2 or above may apply, subject to quarterly eligibility review and IP whitelisting. This is not a generally available public WebSocket path and is outside the project's free/public-only constraint.

The official SBE Level 50 order-book feed is also MMWS-only and provides 50 levels per side, not the preregistered 200 levels. The SBE BBO/RPI feed is Level 1 only; its RPI price/size fields are themselves marked deprecated. Neither can replace the required 200-level synchronized book.

## Additional official changelog corroboration

Bybit's V5 API changelog records on **2026-12-29** that the **RPI feature is deprecated**. This independently corroborates that the problem is not limited to a transport-specific SBE field label: the venue's own API change history marks the underlying RPI feature deprecated. The SBE schema's `isRPI` field therefore cannot be treated as a durable, non-deprecated provenance contract for this preregistered study.

Source: https://bybit-exchange.github.io/docs/changelog/v5 (2026-12-29 entry).

## Decision

Reject the SBE feed as a current candidate for Project 2's signed-flow research contract. It does not solve the deprecated RPI provenance problem, requires institutional MMWS eligibility, and its documented order-book depth is below the 200-level requirement.

No access request, subscription, MMWS connection, data capture, credentials, or live operation is authorized. Do not infer RPI status from the SBE transport, trade IDs, order-book RPI quantities, timestamps, or other fields. Do not weaken the preregistration or substitute 50-level/Level-1 depth.

## Preserved boundaries

- Historical candidate holdout 2026-12-30 remains locked and untouched.
- 2026-12-31 remains data-quality-only.
- PAPER-only operation; no live orders or account endpoints.
- No archive downloads, market-data capture, calculations, markouts, strategy changes, paid services, credentials, new dependencies, or local runtime changes.
- Documentation-only decision; no merge to main.

## Official sources reviewed

- Public JSON trade schema: https://bybit-exchange.github.io/docs/v5/websocket/public/trade
- SBE schema and feed availability: https://bybit-exchange.github.io/docs/v5/sbe/sbe-basic-info
- SBE Public Trade fields: https://bybit-exchange.github.io/docs/v5/sbe/market/public-trade
- MMWS eligibility and access: https://bybit-exchange.github.io/docs/v5/institution/connection/mmws
- SBE Level 50 depth and access: https://bybit-exchange.github.io/docs/v5/sbe/market/level-50
- SBE BBO/RPI fields: https://bybit-exchange.github.io/docs/v5/sbe/market/bbo

Documentation-only source-feasibility gate, stacked directly on Project 2 cycle 277 (#865). No code CI is applicable to this documentation-only decision.
