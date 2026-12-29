# Project 2 — BTC22 real USD-M archive smoke cycle 4

Date: 2026-12-29 (Europe/Zagreb)
Starting point: PR #139 / standalone archive filename symbol/day identity regressions.

## Independent next step

The synthetic identity regressions are green, but they do not prove that the parser accepts the actual Binance USD-M Futures archive format or that the selected BTCUSDT and SOLUSDT raw-trades and daily Kline archives are available and checksum-valid. The highest-value next check is a read-only reconciliation against the public 2026-12-22 archives.

## Isolated change

- Add a dedicated GitHub Actions job that downloads the public BTCUSDT and SOLUSDT USD-M Futures daily trades and 1d Kline ZIPs for 2026-12-22.
- Download each published `.CHECKSUM` sidecar and verify it with `sha256sum -c` before parsing.
- Run the existing reconciler against both symbol/date pairs and print the key totals, counts, differences and status.
- Treat both `VOLUME_RECONCILED` and `REVIEW_REQUIRED` as valid report outcomes; the job verifies archive availability, integrity and parser execution, not trading readiness.
- No exchange API key, account, paid service, live order, funds, production parser change or new Python dependency.

## Safety and evidence limits

- USD-M Futures data only; do not apply the Spot timestamp-unit change to this feed. Binance's official public-data README documents the Spot microsecond change separately and gives millisecond-format USD-M Futures examples.
- Archives are downloaded read-only to the ephemeral GitHub Actions runner. No artifacts are uploaded and no local Lenovo files are touched.
- A successful workflow proves that the selected public archives were downloaded, checksum-verified and parsed. Only a report status of `VOLUME_RECONCILED` means the selected raw/Kline totals agree exactly; `REVIEW_REQUIRED` must remain unresolved.
- No changes to `main`; no merge. PAPER-only boundaries remain in force.

## Verification

- Initial BTCUSDT code/workflow head `5a7fc51005f5adfb8aa42f7d71e759d7200caae1`: GitHub Actions run [52419713829](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52419713829) **SUCCESS, 7/7 jobs**. Both BTCUSDT public ZIP archives downloaded and their SHA-256 sidecars verified **OK**.
- BTCUSDT USD-M Futures reconciliation for 2026-12-22: **`VOLUME_RECONCILED`**. Raw and Kline counts both `7,618,201`; base volume `334560.986`; quote volume `15478758137.03020`; taker-buy base `170590.578`; taker-buy quote `7894786481.46610`; all volume differences and trade-count difference are zero.
- A follow-up update adds the same download, SHA-256 and read-only reconciliation for SOLUSDT. Its exact-head CI result is pending; no SOLUSDT outcome is claimed yet.
- This confirms one historical day of BTCUSDT raw/Kline agreement, not strategy profitability, trading readiness or live execution. Synthetic Python 3.10–3.14 and Windows tests remain separately verified.

**Status:** Draft development branch; no merge to main.
