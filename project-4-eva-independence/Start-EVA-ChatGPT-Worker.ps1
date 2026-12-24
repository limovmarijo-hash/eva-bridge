[CmdletBinding()]
param(
    [string]$Mission = "Continue Project 4 — improve Slobodna EVA safely and verify each change.",
    [ValidateRange(1,100)][int]$MaxCycles = 10,
    [ValidateRange(1,300)][int]$PollSeconds = 5,
    [ValidateRange(30,3600)][int]$TimeoutSeconds = 900,
    [ValidateRange(1024,65535)][int]$DebugPort = 9222
)
$ErrorActionPreference = "Stop"

$PythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
if (-not $PythonCommand) { throw "Python nije pronađen u PATH-u." }
$Python = $PythonCommand.Source
$Worker = Join-Path $PSScriptRoot "chatgpt_ui_worker.py"
$QueueModule = Join-Path $PSScriptRoot "chatgpt_handoff.py"
if (-not (Test-Path -LiteralPath $Worker) -or -not (Test-Path -LiteralPath $QueueModule)) {
    throw "Nedostaju Project 4 ChatGPT worker datoteke. Sinkroniziraj granu prije pokretanja."
}

$PlaywrightCheck = & $Python -c "import playwright" 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "Nedostaje Playwright. Instaliraj ga u ovom Python okruženju naredbom: python -m pip install playwright"
}

$ChromeCandidates = @()
if (-not [string]::IsNullOrWhiteSpace($env:ProgramFiles)) {
    $ChromeCandidates += Join-Path $env:ProgramFiles "Google\Chrome\Application\chrome.exe"
}
if (-not [string]::IsNullOrWhiteSpace($env:ProgramFiles)) {
    $ChromeCandidates += Join-Path $env:ProgramFiles "Google\Chrome\Application\chrome.exe"
}
if (-not [string]::IsNullOrWhiteSpace(${env:ProgramFiles(x86)})) {
    $ChromeCandidates += Join-Path ${env:ProgramFiles(x86)} "Google\Chrome\Application\chrome.exe"
}
if (-not [string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
    $ChromeCandidates += Join-Path $env:LOCALAPPDATA "Google\Chrome\Application\chrome.exe"
}
$ChromeCommand = Get-Command chrome.exe -ErrorAction SilentlyContinue
$Chrome = if ($ChromeCommand) { $ChromeCommand.Source } else {
    $ChromeCandidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
}
if (-not $Chrome) { throw "Google Chrome nije pronađen. Instaliraj ga ili pokreni Chrome ručno s namjenskim profilom i debugging portom." }

$Profile = Join-Path $env:LOCALAPPDATA "EVA\ChatGPTProfile"
$Queue = Join-Path $HOME ".eva\chatgpt-handoff"
New-Item -ItemType Directory -Force -Path $Profile,$Queue | Out-Null
$CdpVersion = "http://127.0.0.1:$DebugPort/json/version"
$CdpReady = $false
try {
    $null = Invoke-RestMethod -Uri $CdpVersion -TimeoutSec 2
    $CdpReady = $true
} catch {}

if (-not $CdpReady) {
    $Arguments = @(
        "--remote-debugging-address=127.0.0.1",
        "--remote-debugging-port=$DebugPort",
        "--user-data-dir=$Profile",
        "https://chatgpt.com/"
    )
    Start-Process -FilePath $Chrome -ArgumentList $Arguments
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try {
            $null = Invoke-RestMethod -Uri $CdpVersion -TimeoutSec 2
            $CdpReady = $true
            break
        } catch {}
    }
}
if (-not $CdpReady) { throw "Namjenski Chrome debugging endpoint nije se pokrenuo na 127.0.0.1:$DebugPort." }

Write-Host ""
Write-Host "Otvoren je zaseban EVA Chrome profil: $Profile"
Write-Host "Prijavi se ručno na ChatGPT u tom prozoru ako već nisi."
Write-Host "Ne koristi postojeći Chrome profil i ne dijeli pristup debugging portu."
[void](Read-Host "Kad je ChatGPT otvoren i prijavljen, pritisni Enter za početak EVA ciklusa")

$Arguments = @(
    $Worker,
    "--queue", $Queue,
    "--cdp", "http://127.0.0.1:$DebugPort",
    "--poll-seconds", "$PollSeconds",
    "--timeout-seconds", "$TimeoutSeconds",
    "--mission", $Mission,
    "--max-cycles", "$MaxCycles"
)
& $Python @Arguments
exit $LASTEXITCODE
