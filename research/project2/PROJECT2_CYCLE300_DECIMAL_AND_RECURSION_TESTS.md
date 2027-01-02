# Project 2 — cycle 300: make Decimal and JSON recursion regressions deterministic

## Trigger

The exact-head CI audit of the Project 2 stack found two unrelated test-contract failures:

1. The full-depth OFI implementation deliberately calculates under a 50-digit Decimal context, while its expected value was calculated under Python's ambient 28-digit default context.
2. The metadata parser test assumed a JSON nesting depth of 10,000 must raise `RecursionError`. That decoder behavior differs across supported Python versions, so the test did not reliably exercise the handler.

## Narrow correction

- Calculate the OFI expected value under the same explicit 50-digit Decimal context as the implementation.
- Exercise the metadata parser's `RecursionError` normalization with a scoped mock of `json.loads`, rather than depending on interpreter-specific nesting limits.
- Keep both checks deterministic and offline.
- Ensure both focused workflows run when their tests or this cycle's documentation change.

## Verification

Require the exact-head OFI workflow matrix (Windows and Ubuntu, Python 3.10–3.14) and the exact-head metadata parser validation job to pass. No archive metadata request or artifact upload is permitted during pull-request validation.

## Preservation

Test and workflow-path changes only. No production strategy/parser changes, market calculations, archive downloads, holdout access, credentials, paid services, new dependencies or local runtime changes. Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No Project 4 changes. Draft/unmerged. No merge to `main`.
