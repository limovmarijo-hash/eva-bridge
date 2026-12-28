# Project 2 — CSV decimal range audit

Date: 2026-12-28  
Branch: `research/project2-csv-decimal-bounds-2026-12-28`  
Base: `ca0fda25968135117846e1f795efaeebed7384ad`  
Scope: defensive parser correction in the synthetic Excel/CSV alternative-income pilot.

## Finding

The generic CSV pilot accepted arbitrarily long integer strings in `parse_amount()`. A sufficiently large Decimal could raise `InvalidOperation` during `quantize(Decimal("0.01"))`, outside the existing conversion exception handler. One malformed or extreme input could therefore terminate the run instead of being reported as a row-level issue.

## Change

- Added an explicit absolute-value ceiling: values with magnitude greater than or equal to EUR 10^18 raise `ValueError("amount_out_of_range")`.
- Added positive and negative oversized-value regression assertions to `test_clean_csv_pilot.py`.
- Documented the accepted numeric range in the pilot README.
- No change to source preservation, duplicate policy, formula neutralization, nautical occupancy prototype, or output schema.

## Verification

Targeted isolated Python checks executed for:
1. comma-decimal amount;
2. European thousands-dot/decimal-comma amount;
3. valid negative amount;
4. positive amount at the rejected upper boundary;
5. oversized negative amount.

Result: 5/5 targeted checks passed.

The previously recorded EVA Local Bridge verification of the base synthetic pilot (commit `0e2ef643442cfcddc8451a49fa74ace7a571f7e3`) passed `py_compile`, 5 generic CSV tests, 7 nautical occupancy tests, and the synthetic CLI demonstration. The complete 12-test suite was **not rerun after this small parser change in this session**; therefore no new full-suite PASS is claimed here.

## Safety and scope

- Synthetic data only.
- No real customer files, outreach, paid service, or live trading.
- PAPER-only crypto research boundary unchanged.
- The change is isolated on this research branch; `main` is unchanged.
