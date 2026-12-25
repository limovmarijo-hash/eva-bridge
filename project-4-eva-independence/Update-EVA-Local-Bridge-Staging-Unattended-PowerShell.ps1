[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Base = Join-Path $env:LOCALAPPDATA "EVA\LocalBridge-Staging"
$ConfigPath = Join-Path $Base "bridge-config.json"
$TaskName = "EVA Local Bridge (Staging)"
$SourceCommit = "a7a1221904a70e01e44950e9444c2973b4ec01fd"
$Files = @(
    @{ Name = "eva_local_bridge.py"; BlobSha = "2b5357c4f4986ef2dc4f25f76715c18a0b042ea8" },
    @{ Name = "bridge_capabilities.py"; BlobSha = "04946f04221c6260ee0e3db8281e10d1b4dd6ee4" }
)

if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) {
    throw "Staging konfiguracija nije pronađena. Stabilna instalacija nije dirana."
}
$Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if (-not $Task) { throw "Staging zadatak '$TaskName' nije pronađen. Stabilna instalacija nije dirana." }
$Marker = Join-Path $Base ".eva-staging-marker"
if (-not (Test-Path -LiteralPath $Marker) -or (Get-Content -LiteralPath $Marker -Raw).Trim() -ne "staging-v0.4.0") {
    throw "Staging marker nije valjan; zaustavljam se radi zaštite stabilne instalacije."
}

$Git = (Get-Command git.exe -ErrorAction Stop).Source
$Python = (Get-Command python.exe -ErrorAction Stop).Source
$Config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
if ($Config.request_branch -ne "requests-v2" -or $Config.result_branch -ne "results-v2") {
    throw "Relay grane ne odgovaraju staging konfiguraciji; ništa nije promijenjeno."
}
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$Backup = Join-Path $Base "backups\unattended-powershell-$Stamp"
$Download = Join-Path $env:TEMP "eva-bridge-update-$Stamp"
New-Item -ItemType Directory -Force -Path $Backup,$Download | Out-Null

$WasRunning = $Task.State -in @("Running", "Queued")
try {
    if ($WasRunning) {
        Stop-ScheduledTask -TaskName $TaskName
        $Deadline = (Get-Date).AddSeconds(20)
        do {
            Start-Sleep -Milliseconds 250
            $Task = Get-ScheduledTask -TaskName $TaskName
        } while ($Task.State -in @("Running", "Queued") -and (Get-Date) -lt $Deadline)
        if ($Task.State -in @("Running", "Queued")) { throw "Staging Bridge se nije zaustavio na vrijeme." }
    }

    foreach ($File in $Files) {
        $Target = Join-Path $Base $File.Name
        if (-not (Test-Path -LiteralPath $Target -PathType Leaf)) {
            throw "Nedostaje postojeća staging datoteka: $($File.Name)"
        }
        Copy-Item -LiteralPath $Target -Destination (Join-Path $Backup $File.Name)
        $Url = "https://raw.githubusercontent.com/limovmarijo-hash/eva-bridge/$SourceCommit/project-4-eva-independence/$($File.Name)"
        $Downloaded = Join-Path $Download $File.Name
        Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Downloaded
        $Blob = (& $Git hash-object $Downloaded).Trim()
        if ($LASTEXITCODE -ne 0 -or $Blob -ne $File.BlobSha) {
            throw "Git blob SHA provjera nije prošla za $($File.Name)."
        }
    }

    Copy-Item -LiteralPath $ConfigPath -Destination (Join-Path $Backup "bridge-config.json")
    foreach ($File in $Files) {
        Copy-Item -LiteralPath (Join-Path $Download $File.Name) -Destination (Join-Path $Base $File.Name) -Force
    }

    if ($Config.PSObject.Properties.Name -contains "auto_approve_powershell") {
        $Config.auto_approve_powershell = $true
    } else {
        $Config | Add-Member -NotePropertyName auto_approve_powershell -NotePropertyValue $true
    }
    $Config | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $ConfigPath -Encoding utf8

    & $Python -m py_compile (Join-Path $Base "eva_local_bridge.py") (Join-Path $Base "bridge_capabilities.py")
    if ($LASTEXITCODE -ne 0) { throw "Python compile provjera nije prošla." }

    Write-Host "EVA_STAGING_AUTO_POWERSHELL_ENABLED"
    Write-Host "Backup: $Backup"
    Write-Host "Only the isolated staging Bridge was changed."
}
catch {
    foreach ($File in $Files) {
        $Saved = Join-Path $Backup $File.Name
        if (Test-Path -LiteralPath $Saved) {
            Copy-Item -LiteralPath $Saved -Destination (Join-Path $Base $File.Name) -Force
        }
    }
    $SavedConfig = Join-Path $Backup "bridge-config.json"
    if (Test-Path -LiteralPath $SavedConfig) {
        Copy-Item -LiteralPath $SavedConfig -Destination $ConfigPath -Force
    }
    throw
}
finally {
    if ($WasRunning) {
        Start-ScheduledTask -TaskName $TaskName
    }
    Remove-Item -LiteralPath $Download -Recurse -Force -ErrorAction SilentlyContinue
}
