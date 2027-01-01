$ErrorActionPreference='Stop'
$src=Join-Path $env:LOCALAPPDATA 'EVA\Project2-Data-Staging\2026-12-22\aggTrades'
$dest=Join-Path $env:LOCALAPPDATA 'EVA\Project2-Data-Staging\2026-12-22-retry\aggTrades'
if(Test-Path -LiteralPath $dest){throw 'DAY22_RETRY_DESTINATION_EXISTS_REFUSE_OVERWRITE'}
New-Item -ItemType Directory -Path $dest -Force | Out-Null

# Reuse only the BTC archive already proven by SHA-256 and ZIP CRC inspection.
$btc='BTCUSDT-aggTrades-2026-12-22.zip'
Copy-Item -LiteralPath (Join-Path $src $btc) -Destination (Join-Path $dest $btc)
Copy-Item -LiteralPath (Join-Path $src "$btc.CHECKSUM") -Destination (Join-Path $dest "$btc.CHECKSUM")
$btcExpected=[regex]::Match([IO.File]::ReadAllText((Join-Path $dest "$btc.CHECKSUM")),'(?i)\b[0-9a-f]{64}\b').Value.ToLowerInvariant()
$btcActual=(Get-FileHash -LiteralPath (Join-Path $dest $btc) -Algorithm SHA256).Hash.ToLowerInvariant()
if($btcActual -ne $btcExpected){throw 'REUSED_BTC_CHECKSUM_MISMATCH'}

# Retry only the invalid SOL archive; preserve the original partial file untouched.
$day='2026-12-22'
$symbol='SOLUSDT'
$name="$symbol-aggTrades-$day.zip"
$zipUrl="https://data.binance.vision/data/futures/um/daily/aggTrades/$symbol/$name"
$sumUrl="$zipUrl.CHECKSUM"
$sumPath=Join-Path $dest "$name.CHECKSUM"
Invoke-WebRequest -UseBasicParsing -Uri $sumUrl -OutFile $sumPath -TimeoutSec 45
$m=[regex]::Match([IO.File]::ReadAllText($sumPath),'(?i)\b[0-9a-f]{64}\b')
if(-not $m.Success){throw 'SOL_CHECKSUM_FORMAT_UNRECOGNIZED'}
$expected=$m.Value.ToLowerInvariant()
$zipPath=Join-Path $dest $name
Invoke-WebRequest -UseBasicParsing -Uri $zipUrl -OutFile $zipPath -TimeoutSec 90
$actual=(Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
if($actual -ne $expected){throw 'SOL_RETRY_CHECKSUM_MISMATCH'}
[pscustomobject]@{
 status='CHECKSUM_PASS'
 date_utc=$day
 reused_valid_btc=$true
 btc_sha256=$btcActual
 sol_zip_bytes=(Get-Item $zipPath).Length
 sol_sha256=$actual
 retry_dir=$dest
 original_partial_sol_preserved=$true
}|ConvertTo-Json
