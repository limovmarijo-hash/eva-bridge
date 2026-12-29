[CmdletBinding()]
param(
    [string]$Model = "qwen2.5:0.5b",
    [string]$BaseUrl = "http://127.0.0.1:11434",
    [string]$MemoryDb = (Join-Path $HOME ".eva\project4-memory.sqlite3")
)

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
$Python = Get-Command python -ErrorAction SilentlyContinue
if (-not $Python) {
    throw "Python nije pronađen u PATH-u."
}

Write-Host "Pokrećem EVA desktop chat..." -ForegroundColor Cyan
Write-Host "Model: $Model"
Write-Host "Memorija Projekta 4: $MemoryDb"
& $Python.Source (Join-Path $ProjectRoot "desktop_chat.py") --model $Model --base-url $BaseUrl --memory-db $MemoryDb
exit $LASTEXITCODE
