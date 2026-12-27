[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Base = Join-Path $env:LOCALAPPDATA "EVA\LocalBridge-Staging"
$ConfigPath = Join-Path $Base "bridge-config.json"
$TaskName = "EVA Local Bridge (Staging)"
$ProjectRoot = Join-Path $HOME "EVA-Automation\Project4-SlobodnaEva"
$SourceCommit = "3c546b90307253190157b22a6935c1319199e7cb"
$Files = @(
    @{ Name = "eva_local_bridge.py"; RelativePath = "eva_local_bridge.py"; BlobSha = "af836dcdc1229d571271f0698743f9e2281df97a" },
    @{ Name = "test_local_bridge.py"; RelativePath = "tests/test_local_bridge.py"; BlobSha = "a63486f7f25b7e74555381482c40ca8d4958d38f" }
)

if (-not (Test-Path -LiteralPath (Join-Path $Base ".eva-staging-marker") -PathType Leaf)) {
    throw "Staging marker nije pronađen. Stabilni Bridge nije promijenjen."
}
if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) {
    throw "Staging konfiguracija nije pronađena."
}
if (-not (Test-Path -LiteralPath $ProjectRoot -PathType Container)) {
    throw "Project 4 direktorij nije pronađen."
}
$Config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
if ($Config.request_branch -ne "requests-v2" -or $Config.result_branch -ne "results-v2") {
    throw "Relay grane nisu requests-v2/results-v2. Zaštitno zaustavljanje."
}
$Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
$WasRunning = $Task.State -in @("Running", "Queued")
$Python = (Get-Command python.exe -ErrorAction Stop).Source
$Git = (Get-Command git.exe -ErrorAction Stop).Source

$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$Backup = Join-Path $Base "backups\git-recovery-$Stamp"
$Work = Join-Path $env:TEMP "eva-bridge-git-recovery-$Stamp"
New-Item -ItemType Directory -Force -Path $Backup,$Work | Out-Null
$PreviousPythonPath = $env:PYTHONPATH
$Updated = $false

try {
    foreach ($File in $Files) {
        $Downloaded = Join-Path $Work $File.Name
        $Url = "https://raw.githubusercontent.com/limovmarijo-hash/eva-bridge/$SourceCommit/project-4-eva-independence/$($File.RelativePath)"
        Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Downloaded
        $ActualSha = (& $Git hash-object $Downloaded).Trim()
        if ($LASTEXITCODE -ne 0 -or $ActualSha -ne $File.BlobSha) {
            throw "SHA provjera nije prošla za $($File.Name)."
        }
    }

    if ($WasRunning) {
        Stop-ScheduledTask -TaskName $TaskName
        Start-Sleep -Seconds 2
    }

    $BridgeFile = Join-Path $Base "eva_local_bridge.py"
    if (-not (Test-Path -LiteralPath $BridgeFile -PathType Leaf)) {
        throw "Postojeća eva_local_bridge.py nije pronađena."
    }
    Copy-Item -LiteralPath $BridgeFile -Destination (Join-Path $Backup "eva_local_bridge.py")
    Copy-Item -LiteralPath (Join-Path $Work "eva_local_bridge.py") -Destination $BridgeFile -Force
    $Updated = $true

    & $Python -m py_compile $BridgeFile
    if ($LASTEXITCODE -ne 0) { throw "Python compile provjera nije prošla." }

    $env:PYTHONPATH = "$Base;$ProjectRoot"
    & $Python (Join-Path $Work "test_local_bridge.py")
    if ($LASTEXITCODE -ne 0) { throw "Regresijski testovi Bridgea nisu prošli." }

    if ($WasRunning) {
        Start-ScheduledTask -TaskName $TaskName
        Start-Sleep -Seconds 3
        $State = (Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop).State
        if ($State -ne "Running") { throw "Staging Bridge nije potvrđen kao Running." }
    } else {
        $State = (Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop).State
    }

    Write-Host ""
    Write-Host "EVA_STAGING_BRIDGE_GIT_RECOVERY_INSTALLED" -ForegroundColor Green
    Write-Host "Source commit: $SourceCommit"
    Write-Host "Scheduled task state: $State"
    Write-Host "Backup: $Backup"
    Write-Host "Stable Bridge and stable scheduled task were not changed."
}
catch {
    if ($Updated) {
        $Saved = Join-Path $Backup "eva_local_bridge.py"
        if (Test-Path -LiteralPath $Saved -PathType Leaf) {
            Copy-Item -LiteralPath $Saved -Destination (Join-Path $Base "eva_local_bridge.py") -Force
        }
    }
    if ($WasRunning) {
        try { Start-ScheduledTask -TaskName $TaskName } catch { }
    }
    throw
}
finally {
    if ($null -eq $PreviousPythonPath) { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
    else { $env:PYTHONPATH = $PreviousPythonPath }
    Remove-Item -LiteralPath $Work -Recurse -Force -ErrorAction SilentlyContinue
}
