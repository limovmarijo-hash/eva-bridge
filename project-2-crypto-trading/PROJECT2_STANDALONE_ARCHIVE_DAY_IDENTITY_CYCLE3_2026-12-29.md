# Project 2 — standalone archive day identity regressions

Date: 2026-12-29 (Europe/Zagreb)
Starting point: PR #134, standalone expected-symbol archive filename checks.

## Independent finding

PR #134 added direct standalone parser regressions for archive filename symbol mismatches. The shared archive identity helper also binds archive filenames to the requested UTC day, but the existing wrong-day regression exercised only the paired reconcile entry point. The standalone raw-trades and Kline parser contracts lacked direct wrong-day tests.

## Isolated change

- Add a synthetic raw archive whose filename day differs from the requested day while its ZIP member retains the requested day; require RAW_ARCHIVE_IDENTITY_MISMATCH.
- Add the symmetric Kline case; require KLINE_ARCHIVE_IDENTITY_MISMATCH.
- Keep parser and reconciliation production code unchanged.
- Extend the existing Python 3.10–3.14 and Windows CI workflow to this branch.

## Boundaries

- Stacked on PR #134; no changes to main, no merge.
- Synthetic archives only; no real market archives or credentials.
- PAPER-only; no live orders, funds, paid services or API subscriptions.
- Real BTCUSDT/SOLUSDT reconciliation remains pending.

## Verification

- Exact-head hosted CI is pending; do not call this cycle verified until all Python and Windows jobs pass.
- No real market archive reconciliation is claimed.

**Status:** Draft development work; no merge to main.
