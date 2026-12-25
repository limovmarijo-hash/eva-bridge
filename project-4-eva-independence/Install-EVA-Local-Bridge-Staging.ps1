[CmdletBinding()]
param(
    [string]$ProjectRoot = "",
    [string]$RelayRepository = "limovmarijo-hash/eva-local-bridge",
    [int]$PollSeconds = 20,
    [switch]$NoAutostart
)

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

if ([string]::IsNullOrWhiteSpace($ProjectRoot)) {
    $DefaultProjectRoot = Join-Path $HOME "EVA-Automation\Project4-SlobodnaEva"
    if (-not (Test-Path -LiteralPath $DefaultProjectRoot -PathType Container)) {
        throw "ProjectRoot nije pronađen. Navedi postojeći ProjectRoot; stabilni Bridge nije promijenjen."
    }
    $ProjectRoot = (Resolve-Path -LiteralPath $DefaultProjectRoot).Path
} else {
    $ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
}
if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot "tests") -PathType Container)) {
    throw "ProjectRoot nema tests direktorij. Staging instalacija je zaustavljena."
}

$PythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
$GitCommand = Get-Command git.exe -ErrorAction SilentlyContinue
if (-not $PythonCommand -or -not $GitCommand) {
    throw "Potrebni su python.exe i git.exe. Stabilni Bridge nije promijenjen."
}
$Python = $PythonCommand.Source
$Git = $GitCommand.Source

if ($RelayRepository -notmatch '^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$') {
    throw "RelayRepository mora biti u obliku vlasnik/naziv."
}

# Verify the authenticated Git credential against GitHub's repository API.
# The token remains in memory and is never written to disk or printed.
$CredentialInput = @"
protocol=https
host=github.com

"@
$CredentialLines = $CredentialInput | & $Git credential fill
if ($LASTEXITCODE -ne 0) {
    throw "Git credential helper nije vratio GitHub vjerodajnicu. Stabilni Bridge nije promijenjen."
}
$TokenLine = $CredentialLines | Where-Object { $_ -like "password=*" } | Select-Object -First 1
if (-not $TokenLine) {
    throw "GitHub vjerodajnica nema password/token polje. Stabilni Bridge nije promijenjen."
}
$GitHubToken = $TokenLine.Substring(9)
$CredentialLines = $null
$TokenLine = $null
if ([string]::IsNullOrWhiteSpace($GitHubToken)) {
    throw "GitHub token je prazan. Stabilni Bridge nije promijenjen."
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
    throw "GitHub API nije potvrdio pristup relay repozitoriju. Provjeri git credential helper; stabilni Bridge nije promijenjen."
}
$GitHubToken = $null
$Headers = $null
if ($RepoInfo.private -ne $true -or $RepoInfo.full_name -ine $RelayRepository) {
    throw "Sigurnosno zaustavljanje: relay repozitorij nije potvrden kao privatni."
}

$Base = Join-Path $env:LOCALAPPDATA "EVA\LocalBridge-Staging"
if (Test-Path -LiteralPath $Base) {
    throw "Staging direktorij već postoji: $Base. Skripta ga neće prepisati. Stabilni Bridge nije promijenjen."
}
$TaskName = "EVA Local Bridge (Staging)"
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    throw ("Zakazani zadatak '{0}' već postoji. Skripta ga neće mijenjati." -f $TaskName)
}

$CreatedBase = $false
$TaskRegistered = $false
try {
    New-Item -ItemType Directory -Path $Base -ErrorAction Stop | Out-Null
    $CreatedBase = $true
    $RelayPath = Join-Path $Base "relay"
    $Logs = Join-Path $Base "logs"
    New-Item -ItemType Directory -Force -Path $Logs | Out-Null

# Download the two reviewed source files from an immutable development commit.
$SourceCommit = "b842ab6ebd0198bb6248140f1aa5995807d12b43"
$SourceFiles = @(
    @{ Name = "eva_local_bridge.py"; BlobSha = "b6e632aafd609aa989e437d2486be93bb1e19ac8" },
    @{ Name = "bridge_capabilities.py"; BlobSha = "694ef275c784488c0b8e801e409a7de510352f30" }
)
foreach ($item in $SourceFiles) {
    $target = Join-Path $Base $item.Name
    $url = "https://raw.githubusercontent.com/limovmarijo-hash/eva-bridge/$SourceCommit/project-4-eva-independence/$($item.Name)"
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $target
    if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
        throw "Preuzimanje $($item.Name) nije uspjelo."
    }
    $actualBlobSha = (& $Git hash-object $target).Trim()
    if ($LASTEXITCODE -ne 0 -or $actualBlobSha -ne $item.BlobSha) {
        throw "SHA provjera datoteke $($item.Name) nije prošla."
    }
}

& $Git clone "https://github.com/$RelayRepository.git" $RelayPath
if ($LASTEXITCODE -ne 0) { throw "Kloniranje privatnog relay repozitorija nije uspjelo." }

function Initialize-StagingBranch([string]$Name) {
    & $Git -C $RelayPath ls-remote --heads origin "refs/heads/$Name" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Ne mogu provjeriti relay granu $Name." }
    $RemoteBranch = & $Git -C $RelayPath ls-remote --heads origin "refs/heads/$Name"
    if ([string]::IsNullOrWhiteSpace(($RemoteBranch -join ""))) {
        & $Git -C $RelayPath switch --orphan $Name
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu pripremiti izoliranu granu $Name." }
        Get-ChildItem -LiteralPath $RelayPath -Force |
            Where-Object { $_.Name -ne ".git" } |
            Remove-Item -Recurse -Force
        @"
# EVA Local Bridge staging — $Name

Izolirani red v2 testne instance. Ne pohranjivati tajne, privatne datoteke ni osobne podatke.
"@ | Set-Content -LiteralPath (Join-Path $RelayPath "README.md") -Encoding utf8
        & $Git -C $RelayPath add README.md
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu dodati README u $Name." }
        & $Git -C $RelayPath -c user.name="EVA Local Bridge Staging" -c user.email="eva-local-bridge-staging@users.noreply.github.com" commit -m "Initialize isolated $Name queue"
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu inicijalizirati $Name." }
        & $Git -C $RelayPath push -u origin $Name
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu objaviti izoliranu granu $Name." }
    }
}

Initialize-StagingBranch "requests-v2"
Initialize-StagingBranch "results-v2"
& $Git -C $RelayPath fetch origin
if ($LASTEXITCODE -ne 0) { throw "Ne mogu osvježiti staging relay." }
$LocalResultBranch = & $Git -C $RelayPath branch --list results-v2
if ([string]::IsNullOrWhiteSpace(($LocalResultBranch -join ""))) {
    & $Git -C $RelayPath switch --track -c results-v2 origin/results-v2
} else {
    & $Git -C $RelayPath switch results-v2
    if ($LASTEXITCODE -eq 0) {
        & $Git -C $RelayPath branch --set-upstream-to=origin/results-v2 results-v2
    }
}
if ($LASTEXITCODE -ne 0) { throw "Ne mogu otvoriti lokalnu granu results-v2." }

& $Python -m py_compile (Join-Path $Base "eva_local_bridge.py") (Join-Path $Base "bridge_capabilities.py")
if ($LASTEXITCODE -ne 0) { throw "Provjera sintakse staging Bridgea nije prošla." }

$Config = [ordered]@{
    project_root = $ProjectRoot
    relay_path = $RelayPath
    remote = "origin"
    poll_seconds = [Math]::Max(10, [Math]::Min(300, $PollSeconds))
    log_path = (Join-Path $Logs "bridge.log")
    lock_path = (Join-Path $Base "bridge.lock")
    request_branch = "requests-v2"
    result_branch = "results-v2"
}
$ConfigPath = Join-Path $Base "bridge-config.json"
$Config | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $ConfigPath -Encoding utf8
"staging-v0.4.0" | Set-Content -LiteralPath (Join-Path $Base ".eva-staging-marker") -Encoding ascii

    $Pythonw = Join-Path (Split-Path $Python -Parent) "pythonw.exe"
if (-not (Test-Path -LiteralPath $Pythonw)) { $Pythonw = $Python }
$AgentPath = Join-Path $Base "eva_local_bridge.py"
$Arguments = '"{0}" --config "{1}"' -f $AgentPath, $ConfigPath
$Action = New-ScheduledTaskAction -Execute $Pythonw -Argument $Arguments
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
$Settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description "Isolated supervised EVA Local Bridge v0.4.0 staging instance" | Out-Null
    $TaskRegistered = $true

    if (-not $NoAutostart) {
        Start-ScheduledTask -TaskName $TaskName
    }

    Write-Host ""
    Write-Host "EVA_LOCAL_BRIDGE_STAGING_INSTALLED" -ForegroundColor Green
    Write-Host "Version: 0.4.0"
    Write-Host "Staging path: $Base"
    Write-Host "Relay queues: requests-v2 / results-v2"
    Write-Host "Scheduled task: $TaskName (Limited user, separate from stable Bridge)"
    Write-Host "Stable %LOCALAPPDATA%\EVA\LocalBridge and task 'EVA Local Bridge' were not modified."
    Write-Host ""
}
catch {
    if ($TaskRegistered) {
        try { Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue } catch {}
        try { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue } catch {}
    }
    if ($CreatedBase -and (Test-Path -LiteralPath $Base)) {
        try { Remove-Item -LiteralPath $Base -Recurse -Force -ErrorAction Stop } catch {
            Write-Warning "Lokalno staging čišćenje nije potpuno; direktorij je ostavljen radi ručnog pregleda."
        }
    }
    throw
}
) {
    throw "RelayRepository mora biti u obliku vlasnik/naziv."
}

# Verify the authenticated Git credential against GitHub's repository API.
# The token remains in memory and is never written to disk or printed.
$CredentialInput = @"
protocol=https
host=github.com

"@
$CredentialLines = $CredentialInput | & $Git credential fill
if ($LASTEXITCODE -ne 0) {
    throw "Git credential helper nije vratio GitHub vjerodajnicu. Stabilni Bridge nije promijenjen."
}
$TokenLine = $CredentialLines | Where-Object { $_ -like "password=*" } | Select-Object -First 1
if (-not $TokenLine) {
    throw "GitHub vjerodajnica nema password/token polje. Stabilni Bridge nije promijenjen."
}
$GitHubToken = $TokenLine.Substring(9)
$CredentialLines = $null
$TokenLine = $null
if ([string]::IsNullOrWhiteSpace($GitHubToken)) {
    throw "GitHub token je prazan. Stabilni Bridge nije promijenjen."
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
    throw "GitHub API nije potvrdio pristup relay repozitoriju. Provjeri git credential helper; stabilni Bridge nije promijenjen."
}
$GitHubToken = $null
$Headers = $null
if ($RepoInfo.private -ne $true -or $RepoInfo.full_name -ine $RelayRepository) {
    throw "Sigurnosno zaustavljanje: relay repozitorij nije potvrden kao privatni."
}

$Base = Join-Path $env:LOCALAPPDATA "EVA\LocalBridge-Staging"
if (Test-Path -LiteralPath $Base) {
    throw "Staging direktorij već postoji: $Base. Skripta ga neće prepisati. Stabilni Bridge nije promijenjen."
}
$TaskName = "EVA Local Bridge (Staging)"
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    throw "Zakazani zadatak '$TaskName' već postoji. Skripta ga neće mijenjati."
}

$CreatedBase = $false
$TaskRegistered = $false
try {
    New-Item -ItemType Directory -Path $Base -ErrorAction Stop | Out-Null
    $CreatedBase = $true
    $RelayPath = Join-Path $Base "relay"
    $Logs = Join-Path $Base "logs"
    New-Item -ItemType Directory -Force -Path $Logs | Out-Null

# Download the two reviewed source files from an immutable development commit.
$SourceCommit = "b842ab6ebd0198bb6248140f1aa5995807d12b43"
$SourceFiles = @(
    @{ Name = "eva_local_bridge.py"; BlobSha = "b6e632aafd609aa989e437d2486be93bb1e19ac8" },
    @{ Name = "bridge_capabilities.py"; BlobSha = "694ef275c784488c0b8e801e409a7de510352f30" }
)
foreach ($item in $SourceFiles) {
    $target = Join-Path $Base $item.Name
    $url = "https://raw.githubusercontent.com/limovmarijo-hash/eva-bridge/$SourceCommit/project-4-eva-independence/$($item.Name)"
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $target
    if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
        throw "Preuzimanje $($item.Name) nije uspjelo."
    }
    $actualBlobSha = (& $Git hash-object $target).Trim()
    if ($LASTEXITCODE -ne 0 -or $actualBlobSha -ne $item.BlobSha) {
        throw "SHA provjera datoteke $($item.Name) nije prošla."
    }
}

& $Git clone "https://github.com/$RelayRepository.git" $RelayPath
if ($LASTEXITCODE -ne 0) { throw "Kloniranje privatnog relay repozitorija nije uspjelo." }

function Initialize-StagingBranch([string]$Name) {
    & $Git -C $RelayPath ls-remote --heads origin "refs/heads/$Name" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Ne mogu provjeriti relay granu $Name." }
    $RemoteBranch = & $Git -C $RelayPath ls-remote --heads origin "refs/heads/$Name"
    if ([string]::IsNullOrWhiteSpace(($RemoteBranch -join ""))) {
        & $Git -C $RelayPath switch --orphan $Name
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu pripremiti izoliranu granu $Name." }
        Get-ChildItem -LiteralPath $RelayPath -Force |
            Where-Object { $_.Name -ne ".git" } |
            Remove-Item -Recurse -Force
        @"
# EVA Local Bridge staging — $Name

Izolirani red v2 testne instance. Ne pohranjivati tajne, privatne datoteke ni osobne podatke.
"@ | Set-Content -LiteralPath (Join-Path $RelayPath "README.md") -Encoding utf8
        & $Git -C $RelayPath add README.md
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu dodati README u $Name." }
        & $Git -C $RelayPath -c user.name="EVA Local Bridge Staging" -c user.email="eva-local-bridge-staging@users.noreply.github.com" commit -m "Initialize isolated $Name queue"
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu inicijalizirati $Name." }
        & $Git -C $RelayPath push -u origin $Name
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu objaviti izoliranu granu $Name." }
    }
}

Initialize-StagingBranch "requests-v2"
Initialize-StagingBranch "results-v2"
& $Git -C $RelayPath fetch origin
if ($LASTEXITCODE -ne 0) { throw "Ne mogu osvježiti staging relay." }
$LocalResultBranch = & $Git -C $RelayPath branch --list results-v2
if ([string]::IsNullOrWhiteSpace(($LocalResultBranch -join ""))) {
    & $Git -C $RelayPath switch --track -c results-v2 origin/results-v2
} else {
    & $Git -C $RelayPath switch results-v2
    if ($LASTEXITCODE -eq 0) {
        & $Git -C $RelayPath branch --set-upstream-to=origin/results-v2 results-v2
    }
}
if ($LASTEXITCODE -ne 0) { throw "Ne mogu otvoriti lokalnu granu results-v2." }

& $Python -m py_compile (Join-Path $Base "eva_local_bridge.py") (Join-Path $Base "bridge_capabilities.py")
if ($LASTEXITCODE -ne 0) { throw "Provjera sintakse staging Bridgea nije prošla." }

$Config = [ordered]@{
    project_root = $ProjectRoot
    relay_path = $RelayPath
    remote = "origin"
    poll_seconds = [Math]::Max(10, [Math]::Min(300, $PollSeconds))
    log_path = (Join-Path $Logs "bridge.log")
    lock_path = (Join-Path $Base "bridge.lock")
    request_branch = "requests-v2"
    result_branch = "results-v2"
}
$ConfigPath = Join-Path $Base "bridge-config.json"
$Config | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $ConfigPath -Encoding utf8
"staging-v0.4.0" | Set-Content -LiteralPath (Join-Path $Base ".eva-staging-marker") -Encoding ascii

    $Pythonw = Join-Path (Split-Path $Python -Parent) "pythonw.exe"
if (-not (Test-Path -LiteralPath $Pythonw)) { $Pythonw = $Python }
$AgentPath = Join-Path $Base "eva_local_bridge.py"
$Arguments = '"' + $AgentPath + '" --config "' + $ConfigPath + '"'
$Action = New-ScheduledTaskAction -Execute $Pythonw -Argument $Arguments
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
$Settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description "Isolated supervised EVA Local Bridge v0.4.0 staging instance" | Out-Null
    $TaskRegistered = $true

    if (-not $NoAutostart) {
        Start-ScheduledTask -TaskName $TaskName
    }

    Write-Host ""
    Write-Host "EVA_LOCAL_BRIDGE_STAGING_INSTALLED" -ForegroundColor Green
    Write-Host "Version: 0.4.0"
    Write-Host "Staging path: $Base"
    Write-Host "Relay queues: requests-v2 / results-v2"
    Write-Host "Scheduled task: $TaskName (Limited user, separate from stable Bridge)"
    Write-Host "Stable %LOCALAPPDATA%\EVA\LocalBridge and task 'EVA Local Bridge' were not modified."
    Write-Host ""
}
catch {
    if ($TaskRegistered) {
        try { Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue } catch {}
        try { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue } catch {}
    }
    if ($CreatedBase -and (Test-Path -LiteralPath $Base)) {
        try { Remove-Item -LiteralPath $Base -Recurse -Force -ErrorAction Stop } catch {
            Write-Warning "Lokalno staging čišćenje nije potpuno; direktorij je ostavljen radi ručnog pregleda."
        }
    }
    throw
}
