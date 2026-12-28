# Project 2 — bind parser archive filename to expected symbol

Date: 2026-12-29 (Europe/Zagreb)
Starting point: PR #128, head `68ce1697fff32458e19f3bf730b65172db8c6d7d`.

## Independent finding

The standalone raw-trades and Kline parser functions accepted an `expected_symbol` argument and checked the ZIP member name against it, but discarded the symbol parsed from the archive filename. A mismatched archive filename could therefore pass the standalone preflight when its ZIP member still named the expected instrument. The paired `reconcile` function already compared the two archive filename symbols, but the parser-level contract was incomplete.

## Isolated correction

- Compare the symbol parsed from each archive filename with the caller-supplied `expected_symbol`.
- Fail closed with `RAW_ARCHIVE_SYMBOL_MISMATCH` or `KLINE_ARCHIVE_SYMBOL_MISMATCH`.
- Add synthetic regressions for both standalone parser entry points, with the ZIP member retaining the expected symbol while the archive filename is renamed to another symbol.
- Include the isolated branch in the existing Python 3.10–3.14 and Windows regression workflow.

## Boundaries

- Stacked on PR #128; no changes to `main`, no merge.
- Synthetic archives only; no real market archive, strategy, live orders, funds, credentials, paid services or API subscriptions.
- PAPER-only. This is a parser identity correction, not proof of actual BTCUSDT/SOLUSDT market reconciliation.
- Source archives remain read-only.

## Verification

- Code commit: `f346082e587c56b2ea9d1465483ad7da195c5ba2`.
- Regression test commit: `a814fa6940772b07fab5bdb2be758e7f8cf4b2b5`.
- Workflow trigger commit: `6da494a06be0ddeb001228c8f02d4814cd1a884a`.
- Exact-head GitHub Actions run `52412064012`: **SUCCESS, 6/6 jobs** — Python 3.10–3.14 and Windows report-path regression job.
- The new raw/Kline expected-symbol regressions passed on all five Python versions; Windows regression job passed.

**Status:** Draft development work; no merge to `main`.
