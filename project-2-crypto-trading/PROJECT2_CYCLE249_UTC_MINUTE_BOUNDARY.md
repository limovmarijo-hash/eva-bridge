# Project 2 — cycle 249: align decisions to UTC-minute boundaries

## Finding

Independent review of cycle 248 found that its loop evaluated `day_start + 60s` through `day_end`, rather than the intended half-open interval `[day_start, day_end)`. This omitted 00:00 UTC and included the next day's 00:00 boundary, shifting the complete decision schedule by one minute.

## Correction

Iterate decision timestamps directly from `day_start` inclusive to `day_end` exclusive in exact 60-second steps. The deterministic control seed uses that same decision timestamp.

## Regression coverage

- A valid quote at the first UTC boundary must be eligible.
- A quote appearing only at the next day's midnight must not become a decision.
- Existing no-lookahead, zero-signal, quote-age, notional, holdout and array-integrity tests remain in force.

## Scope

Historical/PAPER-only. This is a sampling-boundary correction, not a strategy change or profitability claim. No archive or holdout data is downloaded by this cycle. No live trading, credentials, paid data, new dependencies or local runtime changes. Stacked on Project 2 cycle 248 (#795), draft/unmerged; no merge to main.
