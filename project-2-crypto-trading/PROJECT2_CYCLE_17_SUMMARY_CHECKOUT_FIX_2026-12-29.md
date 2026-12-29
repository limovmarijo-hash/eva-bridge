# Project 2 — cycle 17: restore source checkout for thirty-day summary

Date: 2026-12-29

## Starting evidence

Cycle 16 exact-head synthetic tests passed on Python 3.10–3.14 and Windows. All 30 daily real-archive jobs also completed successfully and produced the expected daily artifacts. The final aggregation job failed before executing its boundary validator with ModuleNotFoundError for validate_raw_trade_id_boundaries.

Inspection of the workflow showed that the real-archive-summary job downloaded the report artifacts but did not check out the repository. Its aggregation script imports the repository's Project 2 boundary validator, so the module was unavailable in the runner workspace.

## Isolated correction

- Add actions/checkout@v4 to the real-archive-summary job before the report aggregation script.
- Correct the aggregation step label from sixty to ninety reports, matching the actual 30-day × 3-symbol contract.
- Do not change reconciliation arithmetic, source archives, reports, boundary rules, strategy, execution, or trading behavior.

## Acceptance gate

Require exact-head Project 2 CI on Python 3.10–3.14 and Windows path-guard. The 30-day matrix must complete, and the final summary must import the validator, verify all 90 unique reports across 30 dates and 3 symbols, and complete its boundary checks. Inspect the final summary log and retained evidence artifact.

## Safety boundary

Draft only; no merge to main. PAPER/research only; no exchange accounts, orders, funds, or live trading. No paid services, new dependencies, secrets, or local Lenovo changes.
