[CmdletBinding()]
param(
    [string]$RelayRepository = "limovmarijo-hash/eva-local-bridge",
    [int]$PollSeconds = 30,
    [switch]$RegisterScheduledTask,
    [switch]$StartConsumer
)

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

if ($RelayRepository -notmatch '^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$') {
    throw "RelayRepository mora biti u obliku vlasnik/naziv."
}
$PythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
$GitCommand = Get-Command git.exe -ErrorAction SilentlyContinue
if (-not $PythonCommand -or -not $GitCommand) {
    throw "Potrebni su python.exe i git.exe. Nista nije promijenjeno."
}
$Python = $PythonCommand.Source
$Git = $GitCommand.Source

# Authenticate through the Git credential helper already used by git clone.
# The token stays in memory and is never written to disk or printed.
$CredentialInput = @"
protocol=https
host=github.com

"@
$CredentialLines = $CredentialInput | & $Git credential fill
if ($LASTEXITCODE -ne 0) {
    throw "Git Credential Manager nije vratio GitHub vjerodajnicu. Nista nije promijenjeno."
}
$TokenLine = $CredentialLines | Where-Object { $_ -like "password=*" } | Select-Object -First 1
if (-not $TokenLine) {
    throw "GitHub vjerodajnica nema password/token polje. Nista nije promijenjeno."
}
$GitHubToken = $TokenLine.Substring(9)
$CredentialLines = $null
$TokenLine = $null
if ([string]::IsNullOrWhiteSpace($GitHubToken)) {
    throw "GitHub token je prazan. Nista nije promijenjeno."
}
$Headers = @{
    Authorization = "Bearer $GitHubToken"
    Accept = "application/vnd.github+json"
    "X-GitHub-Api-Version" = "2022-11-28"
}
try {
    $RepoInfo = Invoke-RestMethod -Method Get -Uri "https://api.github.com/repos/$RelayRepository" -Headers $Headers
} catch {
    $GitHubToken = $null
    $Headers = $null
    throw "GitHub API nije potvrdio pristup relay repozitoriju. Provjeri Git credential helper; nista nije promijenjeno."
}
$GitHubToken = $null
$Headers = $null
if ($RepoInfo.private -ne $true -or $RepoInfo.full_name -ine $RelayRepository) {
    throw "Sigurnosno zaustavljanje: relay repozitorij nije potvrden kao privatni. Nista nije promijenjeno."
}

$Base = Join-Path $env:LOCALAPPDATA "EVA\GPT-Handoff-Staging"
$RelayPath = Join-Path $Base "relay"
$TaskName = "EVA - GPT Handoff Consumer (Staging)"
if (Test-Path -LiteralPath $Base) {
    throw "Staging consumer direktorij vec postoji: $Base. Nista nije prepisano."
}
if ($RegisterScheduledTask -and (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue)) {
    throw ("Zakazani zadatak '{0}' vec postoji. Ne mijenjam postojeci zadatak." -f $TaskName)
}
if ($StartConsumer -and -not $RegisterScheduledTask -and
    -not (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue)) {
    throw "Za -StartConsumer najprije mora postojati staging consumer zadatak."
}

$CreatedBase = $false
$TaskRegistered = $false
try {
    New-Item -ItemType Directory -Path $Base -ErrorAction Stop | Out-Null
    $CreatedBase = $true

    # These immutable sources include configurable results-v2 support.
    $SourceCommit = "fd14d63b4442734f40796f1dea73a9af90a476e9"
    $SourceFiles = @(
        @{ Name = "gpt_activation_consumer.py"; BlobSha = "ca05e4ba20e4dc77671748512163b32f16c27179" },
        @{ Name = "eva_local_bridge.py"; BlobSha = "b6e632aafd609aa989e437d2486be93bb1e19ac8" },
        @{ Name = "bridge_capabilities.py"; BlobSha = "694ef275c784488c0b8e801e409a7de510352f30" },
        @{ Name = "Start-Eva-HandoffActivation.ps1"; BlobSha = "6f1e05a2aba8ba44878cb6bffc20b599ce007a5a" }
    )
    foreach ($item in $SourceFiles) {
        if ($item.Name -eq "Start-Eva-HandoffActivation.ps1") {
            $relative = $item.Name
        } else {
            $relative = "project-4-eva-independence/$($item.Name)"
        }
        $target = Join-Path $Base $item.Name
        $url = "https://raw.githubusercontent.com/limovmarijo-hash/eva-bridge/$SourceCommit/$relative"
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $target
        $actualBlobSha = (& $Git hash-object $target).Trim()
        if ($LASTEXITCODE -ne 0 -or $actualBlobSha -ne $item.BlobSha) {
            throw "SHA provjera datoteke $($item.Name) nije prosla."
        }
    }

    & $Git clone --branch results-v2 --single-branch "https://github.com/$RelayRepository.git" $RelayPath
    if ($LASTEXITCODE -ne 0) { throw "Kloniranje privatne results-v2 relay grane nije uspjelo." }

    $CompileFiles = @(
        (Join-Path $Base "gpt_activation_consumer.py"),
        (Join-Path $Base "eva_local_bridge.py"),
        (Join-Path $Base "bridge_capabilities.py")
    )
    & $Python -m py_compile $CompileFiles
    if ($LASTEXITCODE -ne 0) { throw "Python provjera staging consumer datoteka nije prosla." }

    $Config = [ordered]@{
        relay_repo = $RelayPath
        remote = "origin"
        result_branch = "results-v2"
        state_file = (Join-Path $Base "state.json")
        prompt_file = (Join-Path $Base "prompt.txt")
        activation_script = (Join-Path $Base "Start-Eva-HandoffActivation.ps1")
        lock_file = (Join-Path $Base "consumer.lock")
        log_file = (Join-Path $Base "consumer.log")
        poll_seconds = [Math]::Max(15, [Math]::Min(300, $PollSeconds))
    }
    $ConfigPath = Join-Path $Base "consumer-config.json"
    $Config | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $ConfigPath -Encoding utf8

    $RunnerPath = Join-Path $Base "Run-Staging-GPT-Consumer.ps1"
    $runner = @'
$ErrorActionPreference = "Stop"
while ($true) {
    & "__PYTHON__" "__CONSUMER__" --config "__CONFIG__"
    $code = $LASTEXITCODE
    if ($code -eq 3) { Start-Sleep -Seconds 30; continue }
    Start-Sleep -Seconds __POLL__
}
'@
    $runner = $runner.Replace("__PYTHON__", $Python.Replace('"', '""'))
    $runner = $runner.Replace("__CONSUMER__", (Join-Path $Base "gpt_activation_consumer.py").Replace('"', '""'))
    $runner = $runner.Replace("__CONFIG__", $ConfigPath.Replace('"', '""'))
    $runner = $runner.Replace("__POLL__", [string]$Config.poll_seconds)
    Set-Content -LiteralPath $RunnerPath -Value $runner -Encoding UTF8

    if ($RegisterScheduledTask) {
        $Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + $RunnerPath + '"')
        $Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
        $Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
        $Settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
        Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description "Isolated EVA GPT handoff consumer for results-v2" | Out-Null
        $TaskRegistered = $true
    }
    if ($StartConsumer) {
        Start-ScheduledTask -TaskName $TaskName
    }

    Write-Host "EVA_GPT_HANDOFF_STAGING_INSTALLED"
    Write-Host "Path: $Base"
    Write-Host "Relay result branch: results-v2"
    Write-Host "Task: $TaskName"
    Write-Host "Task registered: $TaskRegistered"
    Write-Host "Existing EVA consumer, stable Bridge, activation task, databases and models were not changed."
}
catch {
    if ($TaskRegistered) {
        try { Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue } catch {}
        try { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue } catch {}
    }
    if ($CreatedBase -and (Test-Path -LiteralPath $Base)) {
        try { Remove-Item -LiteralPath $Base -Recurse -Force -ErrorAction Stop } catch {
            Write-Warning "Staging rollback nije potpun; direktorij je ostavljen radi pregleda."
        }
    }
    throw
}
