# Project 2 cycle 77 — three-day BTCUSDT archive audit result

## Verified execution

- GitHub Actions run: [#52687143097](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52687143097)
- Workflow job: `multi-day-archive-audit`
- Audited UTC days: 2026-12-18, 2026-12-19, 2026-12-20
- Runner source revision: `ee2598a35f4c37252934c72747e905acfa6e3b44`
- Final status: `MULTI_DAY_ARCHIVE_CLOCK_AUDIT_OK`
- All daily checks: passed
- Cross-day chronology: passed
- Retained archive bytes: 0
- Downloaded and processed bytes: 986,564,010 (temporary files, removed at job completion)

## Per-day results

| UTC day | Trade rows | Order-book messages | TS matched trades | CTS matched trades |
|---|---:|---:|---:|---:|
| 2026-12-18 | 4,132,053 | 863,907 | 4,131,967 | 4,131,966 |
| 2026-12-19 | 2,502,978 | 863,118 | 2,502,732 | 2,502,732 |
| 2026-12-20 | 2,633,511 | 863,238 | 2,633,433 | 2,633,433 |
| **Total** | **9,268,542** | **2,590,263** | **9,268,132** | **9,268,131** |

Each day passed trade schema/row checks, order-book schema/event checks, TS and CTS alignment checks, and UTC day-bound checks.

## Archive SHA-256

| UTC day | Order-book archive SHA-256 | Trade archive SHA-256 |
|---|---|---|
| 2026-12-18 | `f7a83760f856a95cca68991b777cfe6214d94d5245c2901f7c6fd9a17d0498fc` | `1e0e744718850ce12b2f5b5bfff40356da8073c8cfb6ea86a89ffc5cd6c7c44b` |
| 2026-12-19 | `95dce2797a6ffd4d5c4089fde3ebb0c206cfe1617a025cfaabc9a079deac95ad` | `92b2b54505a92420d725ac650a4a41917e9afe360a98cb25c93a2ecb2a4f667b` |
| 2026-12-20 | `e1c6b9949e019babb86a6a5e1403566a4b79950d35bf88fb9e52f0657bd42204` | `30759a7eaf41fc86435a4c9634a0c9bf552b52bd2147629042e90b6be0b611ab` |

## Boundary finding

The public order-book archive partition repeats one exact boundary event in adjacent daily files. The audit now explicitly accepts exact TS/CTS equality at that partition boundary while rejecting any backward movement. Trade archives remain disjoint and must advance strictly. The book archive's final event may be up to 2,000 ms beyond UTC midnight; larger drift is rejected. This allowance is based on the observed archive behavior and is narrowly bounded.

## Interpretation and limits

This confirms the integrity, schema, per-day clock alignment, and cross-day chronology of the three audited public archive days. It does not validate strategy profitability, execution quality, slippage, or future data. The work remains historical/PAPER only; no live trading, credentials, paid data, or local runtime changes were used.
