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

- Final dual-symbol code/workflow head `299977422ebbfdcc22e4d7d308f93019e997a44c`: push run [52420058953](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52420058953) and PR run [52420065528](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52420065528) both **SUCCESS, 7/7 jobs** — five Python versions, Windows path guard and both real-data reconciliations.
- Both BTCUSDT and SOLUSDT raw-trades/Kline ZIP pairs downloaded successfully; all four Binance SHA-256 sidecars verified **OK**.
- BTCUSDT USD-M Futures, 2026-12-22: **`VOLUME_RECONCILED`**. Raw/Kline counts both `7,618,201`; base volume `334560.986`; quote volume `15478758137.03020`; taker-buy base `170590.578`; taker-buy quote `7894786481.46610`; all volume and trade-count differences are zero.
- SOLUSDT USD-M Futures, 2026-12-22: **`VOLUME_RECONCILED`**. Raw/Kline counts both `1,960,073`; base volume `23934094.21`; quote volume `1405826957.240200`; taker-buy base `11978843.99`; taker-buy quote `703376516.690900`; all volume and trade-count differences are zero.
- The final PR head adds only this evidence document after the successful code/workflow head; no parser or workflow logic changed afterward.
- This confirms one historical day for each of two instruments, not strategy profitability, trading readiness or live execution. Synthetic Python 3.10–3.14 and Windows tests remain separately verified.

**Status:** Draft development branch; no merge to main.
