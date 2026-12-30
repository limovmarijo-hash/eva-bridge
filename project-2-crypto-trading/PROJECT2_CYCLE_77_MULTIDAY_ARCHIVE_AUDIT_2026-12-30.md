# Project 2 — cycle 77: multi-day BTCUSDT archive and clock audit

## Goal

The existing archive audit covers one UTC day. A single-day pass cannot establish that trade and order-book streams remain correctly ordered and aligned across day boundaries.

## Isolated addition

- Add a separate runner for 2–7 consecutive UTC days, defaulting to three.
- Reuse the existing streaming trade and order-book auditors; keep downloaded archives in a temporary directory only.
- Preserve per-day SHA-256, byte counts, schema/integrity metrics, and TS/CTS trade-to-book alignment.
- Require every day's audit to pass, trade clocks to remain inside their UTC day, and book clocks to remain inside the day with a strict two-second boundary grace. The archive partition repeats one exact boundary event in adjacent order-book files; this exact equality is allowed, but any regression is rejected.
- Add offline unit tests and extend the existing exact-PR clock-alignment workflow with Python 3.10–3.14, Windows, and a three-day public archive run.

## Scope and safeguards

Historical/PAPER diagnostics only. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. No raw archives are retained. The multi-day result is a data-quality gate, not evidence of strategy profitability.
