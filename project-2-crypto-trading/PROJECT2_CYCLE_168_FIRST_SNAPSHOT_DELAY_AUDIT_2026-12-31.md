# Project 2 — cycle 168: first-snapshot delay audit

This is a documentation-only interpretation of the exact-head cycle 167 archive artifact. It does not repeat either public archive download or alter scanner, matching, strategy, fees, slippage, or trading behavior.

## Evidence source

- Cycle 167 exact head: `a79571db96a2d8cb8e1922229c8b04aa1427bc80`.
- GitHub Actions archive workflow: run `52961953410`, conclusion `success`.
- Artifact: `project2-signed-flow-markout-cycle167`, artifact ID `18327613410`.
- Artifact SHA-256: `094e8af5c34ddc4550f7b649afe6c368bce5a722a264fc8b4b30f42297971b3b`.
- Both reports have `EVENT_WINDOW_SCAN_OK`; complete archive byte counts matched the advertised content lengths. The independent `ts` and `cts` outputs were inspected.

## First-following-snapshot timing

The snapshot delay is calculated from the exact last in-gap trade timestamp (retained as a decimal millisecond value) to the first following snapshot timestamp for each clock.

| Date | Clock | Last in-gap trade (ms) | First following snapshot (ms) | Delay |
|---|---|---:|---:|---:|
| 2026-12-15 | cts | 1797321270468.7 | 1797321270485 | 16.3 ms |
| 2026-12-15 | ts | 1797321270468.7 | 1797321270488 | 19.3 ms |
| 2026-12-17 | cts | 1797497789029.9 | 1797497789280 | 250.1 ms |
| 2026-12-17 | ts | 1797497789029.9 | 1797497789284 | 254.1 ms |

The two clocks therefore differ by 3.0 ms on 2026-12-15 and 4.0 ms on 2026-12-17 for the selected following snapshot. More importantly, the first-snapshot delays differ substantially between the two dates: about 16–19 ms versus 250–254 ms.

## Interpretation with the delay made explicit

- **2026-12-15:** 738 in-gap trades; net aggressive size `-25.350 BTC`; signed size imbalance approximately `-0.545302`. The first-to-last trade price change was `-10.80 USD` (`-2.4451 bps`). The first-snapshot raw markout was approximately `-0.0113225 bps`; flow-aligned markout was approximately `+0.0113225 bps`.
- **2026-12-17:** 43 in-gap trades; net aggressive size `+0.150 BTC`; signed size imbalance approximately `+0.449102`. The first-to-last trade price change was `+3.40 USD` (`+0.7538 bps`). The first-snapshot raw and flow-aligned markouts were approximately `+0.0110847 bps`.

Within each date, `ts` and `cts` produced matching trade populations, flow summaries, and markout values in this artifact. Their snapshot timestamps differ by the small clock offsets shown above.

## Limits and next research implication

These are two previously selected outlier windows, not a representative sample. The first-following-snapshot markout is an event-time observation, not a fixed 1-second, 5-second, or 30-second horizon. Because the snapshot delays differ by more than an order of magnitude, the two tiny positive flow-aligned values must not be treated as directly comparable fixed-horizon returns, causal evidence, or a repeatable trading edge.

The useful next measurement is a broader, pre-specified set of independent windows with the snapshot delay retained alongside every markout. Do not select windows after observing the markout, and do not change strategy assumptions from these two observations.

PAPER/research-only. Documentation only; no live trading, order simulation, credentials, paid services, new dependencies, or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 167, not `main`.
