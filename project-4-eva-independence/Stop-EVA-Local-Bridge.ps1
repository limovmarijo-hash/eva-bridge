$ErrorActionPreference = "Continue"
Stop-ScheduledTask -TaskName "EVA Local Bridge" -ErrorAction SilentlyContinue
$Base = Join-Path $env:LOCALAPPDATA "EVA\LocalBridge"
$Lock = Join-Path $Base "bridge.lock"
if (Test-Path $Lock) {
    try {
        $ProcessId = [int](Get-Content -LiteralPath $Lock -Raw)
        Stop-Process -Id $ProcessId -ErrorAction SilentlyContinue
    } catch {}
}
Write-Host "Zatraženo je zaustavljanje EVA Local Bridge procesa."
