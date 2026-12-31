$ErrorActionPreference = "Stop"
$Base = Join-Path $env:LOCALAPPDATA "EVA\LocalBridge"
$Agent = Join-Path $Base "eva_local_bridge.py"
$Config = Join-Path $Base "bridge-config.json"
$Python = Get-Command python.exe -ErrorAction Stop
if (-not (Test-Path $Agent) -or -not (Test-Path $Config)) {
    throw "EVA Local Bridge nije instaliran. Pokreni Install-EVA-Local-Bridge.ps1 iz direktorija Projekta 4."
}
& $Python.Source $Agent --config $Config
