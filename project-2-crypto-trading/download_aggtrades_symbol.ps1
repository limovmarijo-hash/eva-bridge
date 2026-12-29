[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidatePattern('^\d{4}-\d{2}-\d{2}$')]
    [string]$Date,
    [Parameter(Mandatory=$true)]
    [ValidateSet('BTCUSDT','SOLUSDT')]
    [string]$Symbol
)
$ErrorActionPreference='Stop'
[void][DateTime]::ParseExact($Date,'yyyy-MM-dd',[Globalization.CultureInfo]::InvariantCulture)
$root=Join-Path $env:LOCALAPPDATA "EVA\Project2-Data-Staging\$Date\aggTrades"
if(-not (Test-Path -LiteralPath $root)){New-Item -ItemType Directory -Path $root -Force|Out-Null}
$name="$Symbol-aggTrades-$Date.zip"
$zipPath=Join-Path $root $name
$sumPath=Join-Path $root "$name.CHECKSUM"
$zipUrl="https://data.binance.vision/data/futures/um/daily/aggTrades/$Symbol/$name"
$sumUrl="$zipUrl.CHECKSUM"

if(Test-Path -LiteralPath $zipPath){
    if(-not (Test-Path -LiteralPath $sumPath)){throw 'EXISTING_ZIP_WITHOUT_CHECKSUM_REFUSE_OVERWRITE'}
    $m=[regex]::Match([IO.File]::ReadAllText($sumPath),'(?i)\b[0-9a-f]{64}\b')
    if(-not $m.Success){throw 'EXISTING_CHECKSUM_FORMAT_INVALID'}
    $expected=$m.Value.ToLowerInvariant()
    $actual=(Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if($actual -ne $expected){throw 'EXISTING_ARCHIVE_HASH_MISMATCH_REFUSE_OVERWRITE'}
    [pscustomobject]@{status='ALREADY_VALID';date_utc=$Date;symbol=$Symbol;zip_bytes=(Get-Item $zipPath).Length;sha256=$actual;path=$zipPath}|ConvertTo-Json
    exit 0
}

if(-not (Test-Path -LiteralPath $sumPath)){
    Invoke-WebRequest -UseBasicParsing -Uri $sumUrl -OutFile $sumPath -TimeoutSec 45
}
$m=[regex]::Match([IO.File]::ReadAllText($sumPath),'(?i)\b[0-9a-f]{64}\b')
if(-not $m.Success){throw 'CHECKSUM_FORMAT_UNRECOGNIZED'}
$expected=$m.Value.ToLowerInvariant()
Invoke-WebRequest -UseBasicParsing -Uri $zipUrl -OutFile $zipPath -TimeoutSec 120
$actual=(Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
if($actual -ne $expected){throw 'DOWNLOADED_ARCHIVE_HASH_MISMATCH'}
[pscustomobject]@{status='CHECKSUM_PASS';date_utc=$Date;symbol=$Symbol;zip_bytes=(Get-Item $zipPath).Length;sha256=$actual;path=$zipPath}|ConvertTo-Json
