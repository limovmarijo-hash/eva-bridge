[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Base = Join-Path $env:LOCALAPPDATA "EVA\LocalBridge-Staging"
$ProjectRoot = Join-Path $HOME "EVA-Automation\Project4-SlobodnaEva"
$TaskName = "EVA Local Bridge (Staging)"
$PythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
$GitCommand = Get-Command git.exe -ErrorAction SilentlyContinue

if (-not (Test-Path -LiteralPath (Join-Path $Base ".eva-staging-marker") -PathType Leaf)) {
    throw "Staging marker not found. No Bridge files were changed."
}
if (-not (Test-Path -LiteralPath $ProjectRoot -PathType Container)) {
    throw "Project 4 directory not found. No Bridge files were changed."
}
if (-not $PythonCommand -or -not $GitCommand) {
    throw "python.exe and git.exe are required. No Bridge files were changed."
}

$Python = $PythonCommand.Source
$Git = $GitCommand.Source
$SourceCommit = "9ba96b646682c05f4e995702aa1ac5d935aaebe9"
$SourceBlobSha = "694541249c7ababa716980b467e43da2a5c1a7eb"
$TestBlobSha = "c1cf3817820ee2de72534a528882ca3bcf45610f"

$Work = Join-Path $env:TEMP ("eva-window-cleanup-" + [Guid]::NewGuid().ToString("N"))
$Backup = Join-Path $Base ("Backups\WindowCleanup-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
New-Item -ItemType Directory -Force -Path $Work,$Backup | Out-Null
$PreviousPythonPath = $env:PYTHONPATH
$Target = Join-Path $Base "bridge_capabilities.py"
$Changed = $false

try {
    $SourcePath = Join-Path $Work "bridge_capabilities.py"
    $TestPath = Join-Path $Work "test_bridge_capabilities.py"

    $SourceUrl = "https://raw.githubusercontent.com/limovmarijo-hash/eva-bridge/$SourceCommit/project-4-eva-independence/bridge_capabilities.py"
    $TestUrl = "https://raw.githubusercontent.com/limovmarijo-hash/eva-bridge/$SourceCommit/project-4-eva-independence/tests/test_bridge_capabilities.py"

    Invoke-WebRequest -UseBasicParsing -Uri $SourceUrl -OutFile $SourcePath
    Invoke-WebRequest -UseBasicParsing -Uri $TestUrl -OutFile $TestPath

    if ((& $Git hash-object $SourcePath).Trim() -ne $SourceBlobSha) {
        throw "bridge_capabilities.py SHA verification failed."
    }
    if ((& $Git hash-object $TestPath).Trim() -ne $TestBlobSha) {
        throw "test_bridge_capabilities.py SHA verification failed."
    }

    if (-not (Test-Path -LiteralPath $Target -PathType Leaf)) {
        throw "Staging bridge_capabilities.py was not found."
    }
    Copy-Item -LiteralPath $Target -Destination (Join-Path $Backup "bridge_capabilities.py")
    Copy-Item -LiteralPath $SourcePath -Destination $Target -Force
    $Changed = $true

    $env:PYTHONPATH = "$Base;$ProjectRoot"
    & $Python -m py_compile $Target
    if ($LASTEXITCODE -ne 0) { throw "Python compile check failed." }

    & $Python $TestPath
    if ($LASTEXITCODE -ne 0) { throw "Window cleanup capability tests failed." }

    $null = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
    $PowerShell = (Get-Command powershell.exe -ErrorAction Stop).Source
    $RestartCode = "Start-Sleep -Seconds 12; Stop-ScheduledTask -TaskName '$TaskName' -ErrorAction SilentlyContinue; Start-Sleep -Seconds 2; Start-ScheduledTask -TaskName '$TaskName'"
    $EncodedRestart = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($RestartCode))
    Start-Process -FilePath $PowerShell -ArgumentList @(
        "-NoProfile", "-WindowStyle", "Hidden", "-EncodedCommand", $EncodedRestart
    ) -WindowStyle Hidden

    Write-Host ""
    Write-Host "EVA_CHATGPT_WINDOW_CLEANUP_INSTALLED" -ForegroundColor Green
    Write-Host "Source commit: $SourceCommit"
    Write-Host "Backup: $Backup"
    Write-Host "Python compile: passed"
    Write-Host "Capability tests: passed"
    Write-Host "Staging Bridge restart: scheduled in 12 seconds"
    Write-Host "Stable Bridge and existing Chrome windows were not modified by the installer."
}
catch {
    if ($Changed -and (Test-Path -LiteralPath (Join-Path $Backup "bridge_capabilities.py") -PathType Leaf)) {
        Copy-Item -LiteralPath (Join-Path $Backup "bridge_capabilities.py") -Destination $Target -Force
    }
    throw
}
finally {
    if ($null -eq $PreviousPythonPath) {
        Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
    } else {
        $env:PYTHONPATH = $PreviousPythonPath
    }
    Remove-Item -LiteralPath $Work -Recurse -Force -ErrorAction SilentlyContinue
}
