[CmdletBinding()]
param(
    [switch]$StartConsumer
)

$ErrorActionPreference = 'Stop'
$Base = Join-Path $env:LOCALAPPDATA 'EVA\GPT-Handoff-Staging'
$ConfigPath = Join-Path $Base 'consumer-config.json'
$ConsumerPath = Join-Path $Base 'gpt_activation_consumer.py'
$ActivationPath = Join-Path $Base 'Start-Eva-HandoffActivation.ps1'
$TaskName = 'EVA - GPT Handoff Consumer (Staging)'
$SourceCommit = '9e8749f85e1060cc838d7fd62efa5687fe1460f2'
$Python = (Get-Command python.exe -ErrorAction Stop).Source
$Git = (Get-Command git.exe -ErrorAction Stop).Source

if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) {
    throw 'Staging consumer config nije pronađen; postojeća instalacija nije mijenjana.'
}
if (-not (Test-Path -LiteralPath $ConsumerPath -PathType Leaf) -or
    -not (Test-Path -LiteralPath $ActivationPath -PathType Leaf)) {
    throw 'Staging consumer datoteke nisu potpune; postojeća instalacija nije mijenjana.'
}
$Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if (-not $Task) {
    throw "Postojeći staging consumer zadatak '$TaskName' nije pronađen; ništa nije promijenjeno."
}
$Config = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
if ($Config.result_branch -ne 'results-v2') {
    throw 'Staging consumer nije konfiguriran za results-v2; ništa nije promijenjeno.'
}
$RelayPath = [string]$Config.relay_repo
if (-not $RelayPath -or -not (Test-Path -LiteralPath (Join-Path $RelayPath '.git'))) {
    throw 'Staging relay clone nije pronađen; ništa nije promijenjeno.'
}
& $Git -C $RelayPath ls-remote --exit-code --heads origin results-v2 | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw 'Staging relay nema dohvatljivu results-v2 granu; ništa nije promijenjeno.'
}

$Timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$BackupRoot = Join-Path $env:LOCALAPPDATA "EVA\InstallBackups\GPT-Handoff-Staging-Hotfix-$Timestamp"
$DownloadRoot = Join-Path $Base ".hotfix-$Timestamp"
New-Item -ItemType Directory -Force -Path $BackupRoot,$DownloadRoot | Out-Null

$Files = @(
    @{
        Name = 'gpt_activation_consumer.py'
        Destination = $ConsumerPath
        Relative = 'project-4-eva-independence/gpt_activation_consumer.py'
        BlobSha = 'ca05e4ba20e4dc77671748512163b32f16c27179'
    },
    @{
        Name = 'Start-Eva-HandoffActivation.ps1'
        Destination = $ActivationPath
        Relative = 'Start-Eva-HandoffActivation.ps1'
        BlobSha = '6f1e05a2aba8ba44878cb6bffc20b599ce007a5a'
    }
)

$WasRunning = $Task.State -eq 'Running'
$Changed = @()
try {
    foreach ($File in $Files) {
        $Downloaded = Join-Path $DownloadRoot $File.Name
        $Uri = "https://raw.githubusercontent.com/limovmarijo-hash/eva-bridge/$SourceCommit/$($File.Relative)"
        Invoke-WebRequest -UseBasicParsing -Uri $Uri -OutFile $Downloaded
        $ActualBlobSha = (& $Git hash-object $Downloaded).Trim()
        if ($LASTEXITCODE -ne 0 -or $ActualBlobSha -ne $File.BlobSha) {
            throw "SHA provjera datoteke $($File.Name) nije prošla."
        }
        if ($File.Name -eq 'gpt_activation_consumer.py') {
            & $Python -c "import ast,pathlib,sys; ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'), filename=sys.argv[1])" $Downloaded
            if ($LASTEXITCODE -ne 0) { throw 'Python sintaksa staging consumer datoteke nije valjana.' }
        } else {
            $Tokens = $null
            $ParseErrors = $null
            [System.Management.Automation.Language.Parser]::ParseFile(
                $Downloaded, [ref]$Tokens, [ref]$ParseErrors
            ) | Out-Null
            if ($ParseErrors.Count -gt 0) { throw "PowerShell launcher nije valjan: $($ParseErrors[0].Message)" }
            $LauncherText = [System.IO.File]::ReadAllText($Downloaded)
            if ($LauncherText -notmatch 'Get-CorrelatedResponseText' -or
                $LauncherText -notmatch '\$ResponseBeginAt') {
                throw 'Staging launcher nema provjeru drugog assistant marker para.'
            }
        }
        $Backup = Join-Path $BackupRoot $File.Name
        Copy-Item -LiteralPath $File.Destination -Destination $Backup
    }

    if ($WasRunning) {
        Stop-ScheduledTask -TaskName $TaskName
        $Stopped = $false
        for ($i = 0; $i -lt 30; $i++) {
            Start-Sleep -Seconds 1
            $Current = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
            if ($Current.State -ne 'Running') { $Stopped = $true; break }
        }
        if (-not $Stopped) { throw 'Staging consumer nije se zaustavio u predviđenom roku.' }
    }

    foreach ($File in $Files) {
        $Temporary = $File.Destination + '.eva-hotfix-tmp'
        Copy-Item -LiteralPath (Join-Path $DownloadRoot $File.Name) -Destination $Temporary -Force
        Move-Item -LiteralPath $Temporary -Destination $File.Destination -Force
        $Changed += $File
    }

    & $Python -c "import ast,pathlib,sys; ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'), filename=sys.argv[1])" $ConsumerPath
    if ($LASTEXITCODE -ne 0) { throw 'Instalirana staging consumer datoteka nije prošla provjeru sintakse.' }
    $Tokens = $null
    $ParseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile(
        $ActivationPath, [ref]$Tokens, [ref]$ParseErrors
    ) | Out-Null
    if ($ParseErrors.Count -gt 0) { throw 'Instalirani staging launcher nije prošao provjeru sintakse.' }

    if ($WasRunning -or $StartConsumer) {
        Start-ScheduledTask -TaskName $TaskName
    }
}
catch {
    foreach ($File in $Changed) {
        $Backup = Join-Path $BackupRoot $File.Name
        if (Test-Path -LiteralPath $Backup -PathType Leaf) {
            Copy-Item -LiteralPath $Backup -Destination $File.Destination -Force
        }
    }
    if ($WasRunning) {
        try { Start-ScheduledTask -TaskName $TaskName } catch { }
    }
    throw
}
finally {
    Remove-Item -LiteralPath $DownloadRoot -Recurse -Force -ErrorAction SilentlyContinue
    Get-ChildItem -LiteralPath $Base -Filter '*.eva-hotfix-tmp' -File -ErrorAction SilentlyContinue |
        Remove-Item -Force -ErrorAction SilentlyContinue
}

Write-Host 'EVA_GPT_HANDOFF_STAGING_HOTFIX_INSTALLED'
Write-Host "Backup: $BackupRoot"
Write-Host "Consumer task was running: $WasRunning"
Write-Host "Consumer start requested: $([bool]($WasRunning -or $StartConsumer))"
Write-Host 'Only the staging consumer and its staging launcher were updated.'
Write-Host 'Stable consumer, Local Bridge, existing EVA activation task, relay data, databases, and models were not changed.'
