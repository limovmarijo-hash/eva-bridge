# Binance USD-M Futures — seven-day 1m Kline validation
Date: 2026-12-28  
UTC date range: 2026-12-20 through 2026-12-26  
Symbols: BTCUSDT, SOLUSDT  
Status: PASS — 14 minute archives and 14 daily archives validated; all minute sums reconcile exactly to daily Klines.

## Acquisition

Local Bridge task 1cd01fdfae375277e0552901936ef7a8 downloaded 14 official daily 1m Kline archives. Every local SHA-256 matched its official sidecar.

A separate task f83ff8998f9dea375ec53cea431b9b75 downloaded the 14 matching daily 1d Kline archives; every local SHA-256 matched its official sidecar.

No market data was committed to GitHub. Local manifests and validation output remain under:
- %LOCALAPPDATA%\EVA\Project2-Data-Staging\2026-12-20_to_2026-12-26\klines_1m
- %LOCALAPPDATA%\EVA\Project2-Data-Staging\2026-12-20_to_2026-12-26\klines_1d

## Structural validation

Local Bridge task 19e1e4dddd146c55dddf216e4f681516 completed with exit_code=0 and overall_status=PASS.

For each of 14 symbol/date pairs:
- official SHA-256: PASS;
- ZIP CRC: PASS;
- exact 12-column USD-M Futures Kline header: PASS;
- exactly 1,440 one-minute rows;
- first bar opens at 00:00:00 UTC and last at 23:59:00 UTC;
- every open timestamp is exactly 60,000 ms after the preceding one;
- every close timestamp is exactly open timestamp + 59,999 ms;
- OHLC ordering and positive-price checks: PASS;
- volume, quote volume, taker-buy volume and trade-count non-negativity: PASS;
- taker-buy volume does not exceed total volume.

## Independent daily reconciliation

The sum of all 1,440 one-minute bars matches the official 1d Kline exactly for every date and symbol on:
- base volume;
- quote volume;
- taker-buy base volume;
- taker-buy quote volume;
- trade count.

This is a strong internal consistency check for the seven-day 1m price/volume series. It is not a reconstruction from aggTrades and does not prove execution quality or predictive value.

Validation report:
%LOCALAPPDATA%\EVA\Project2-Data-Staging\2026-12-20_to_2026-12-26\klines_1m_week_validation.json

## Research boundary and next step

The seven-day 1m Kline series can provide a consistent price/return reference for exploratory offline analysis. It must not be used to claim that minute bars reconstructed from aggTrades are identical; aggTrades and Klines are separate source products.

Only three of the seven days (2026-12-24, 25 and 26) currently have validated aggTrades for both symbols. The next data-acquisition step is to extend aggTrades backwards, one UTC day at a time, beginning with 2026-12-23. Do not calculate a seven-day flow baseline until all intended aggTrades days pass checksum, ZIP CRC, schema, ID and timestamp checks.

No backtest, PnL, signal, live order or strategy promotion is implied by this data validation. PAPER-only controls remain unchanged.
