[CmdletBinding()]
param(
    [string]$ProjectRoot = "$env:USERPROFILE\EVA-Automation\Project4-SlobodnaEva",
    [switch]$RestartLocalBridge
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$Source = Join-Path $PSScriptRoot 'eva_local_bridge.py'
$InstallRoot = Join-Path $env:LOCALAPPDATA 'EVA\LocalBridge'
$Installed = Join-Path $InstallRoot 'eva_local_bridge.py'
$ConfigPath = Join-Path $InstallRoot 'bridge-config.json'
$TaskName = 'EVA Local Bridge'

if (-not (Test-Path -LiteralPath $Source -PathType Leaf)) { throw 'Nedostaje izvorni eva_local_bridge.py.' }
if (-not (Test-Path -LiteralPath $Installed -PathType Leaf)) { throw 'Postojeci Local Bridge nije instaliran.' }
if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) { throw 'Nedostaje konfiguracija Local Bridgea.' }
if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot 'tests') -PathType Container)) { throw 'Project 4 tests direktorij nije pronaden.' }

$PythonCommand = Get-Command python.exe -ErrorAction Stop
$Python = $PythonCommand.Source
$Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if (-not $Task) { throw "Postojeci zadatak '$TaskName' nije pronaden; nista nije promijenjeno." }

# Validate the candidate before changing the installed agent.
& $Python -c "import ast,pathlib,sys; ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8-sig'), filename=sys.argv[1])" $Source
if ($LASTEXITCODE -ne 0) { throw 'Nova verzija Bridgea nije sintakticki valjana.' }

$Config = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($Required in @('project_root','relay_path','remote','poll_seconds','log_path','lock_path')) {
    if (-not ($Config.PSObject.Properties.Name -contains $Required)) {
        throw "Konfiguraciji nedostaje obavezno polje: $Required"
    }
}
$BackupRoot = Join-Path $env:LOCALAPPDATA ("EVA\InstallBackups\RemotePowerShell-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Force -Path $BackupRoot | Out-Null
$BackupAgent = Join-Path $BackupRoot 'eva_local_bridge.py'
$BackupConfig = Join-Path $BackupRoot 'bridge-config.json'
Copy-Item -LiteralPath $Installed -Destination $BackupAgent
Copy-Item -LiteralPath $ConfigPath -Destination $BackupConfig

$TemporaryAgent = Join-Path $InstallRoot 'eva_local_bridge.py.new'
$TemporaryConfig = Join-Path $InstallRoot 'bridge-config.json.new'
try {
    Copy-Item -LiteralPath $Source -Destination $TemporaryAgent -Force
    Move-Item -LiteralPath $TemporaryAgent -Destination $Installed -Force
    $Config | Add-Member -NotePropertyName allow_remote_powershell -NotePropertyValue $true -Force
    $Json = $Config | ConvertTo-Json -Depth 10
    [System.IO.File]::WriteAllText($TemporaryConfig, $Json, (New-Object System.Text.UTF8Encoding($false)))
    Move-Item -LiteralPath $TemporaryConfig -Destination $ConfigPath -Force

    & $Python -c "import ast,pathlib,sys; ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8-sig'), filename=sys.argv[1])" $Installed
    if ($LASTEXITCODE -ne 0) { throw 'Instalirana verzija Bridgea nije prosla provjeru sintakse.' }

    if ($RestartLocalBridge) {
        Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        Start-ScheduledTask -TaskName $TaskName
    }
}
catch {
    Copy-Item -LiteralPath $BackupAgent -Destination $Installed -Force
    Copy-Item -LiteralPath $BackupConfig -Destination $ConfigPath -Force
    Remove-Item -LiteralPath $TemporaryAgent,$TemporaryConfig -Force -ErrorAction SilentlyContinue
    throw
}

Write-Host 'EVA_REMOTE_POWERSHELL_ENABLED'
Write-Host "Backup: $BackupRoot"
Write-Host 'Allowlisted operations and the existing scheduled task definition were preserved.'
if (-not $RestartLocalBridge) {
    Write-Host "Restart '$TaskName' when ready so the updated agent is loaded."
}
else {
    Write-Host "Restart requested for '$TaskName'; verify its log before submitting a script."
}
