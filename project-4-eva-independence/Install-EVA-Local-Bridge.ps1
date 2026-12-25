[CmdletBinding()]
param(
    [string]$ProjectRoot = "",
    [string]$RelayRepository = "",
    [int]$PollSeconds = 20,
    [switch]$NoAutostart
)

$ErrorActionPreference = "Stop"
# gh.exe reports an expected "repository not found" on stderr when the private relay
# does not exist yet. In PowerShell 7, prevent native stderr from becoming a
# terminating ErrorRecord so the installer can inspect $LASTEXITCODE and create it.
$PSNativeCommandUseErrorActionPreference = $false
if ([string]::IsNullOrWhiteSpace($ProjectRoot)) {
    $ProjectRoot = (Resolve-Path $PSScriptRoot).Path
} else {
    $ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
}
if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot "tests") -PathType Container)) {
    throw "Odabrani ProjectRoot nema tests direktorij. Instalacija je zaustavljena prije promjena."
}
$BridgeSource = Join-Path $PSScriptRoot "eva_local_bridge.py"
if (-not (Test-Path -LiteralPath $BridgeSource)) {
    throw "Nedostaje eva_local_bridge.py u direktoriju Projekta 4."
}

$PythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
if (-not $PythonCommand) { throw "Python nije pronađen u PATH-u." }
$Python = $PythonCommand.Source
$Pythonw = Join-Path (Split-Path $Python -Parent) "pythonw.exe"
if (-not (Test-Path -LiteralPath $Pythonw)) { $Pythonw = $Python }

$Gh = Get-Command gh.exe -ErrorAction SilentlyContinue
if (-not $Gh) {
    $KnownGhPaths = @(
        (Join-Path $env:ProgramFiles "GitHub CLI\gh.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\GitHub CLI\gh.exe")
    )
    $KnownGh = $KnownGhPaths | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if ($KnownGh) { $Gh = [pscustomobject]@{ Source = $KnownGh } }
}
if (-not $Gh) { throw "GitHub CLI (gh) nije pronađen u PATH-u ni na uobičajenim lokacijama." }
$Git = Get-Command git.exe -ErrorAction SilentlyContinue
if (-not $Git) {
    # Build candidates only from environment roots that actually exist.
    # Join-Path throws in Windows PowerShell 5.1 when -Path is null.
    $KnownGitPaths = @()
    if (-not [string]::IsNullOrWhiteSpace($env:ProgramFiles)) {
        $KnownGitPaths += Join-Path $env:ProgramFiles "Git\cmd\git.exe"
        $KnownGitPaths += Join-Path $env:ProgramFiles "Git\bin\git.exe"
        $KnownGitPaths += Join-Path $env:ProgramFiles "Git\mingw64\bin\git.exe"
    }
    if (-not [string]::IsNullOrWhiteSpace(${env:ProgramFiles(x86)})) {
        $KnownGitPaths += Join-Path ${env:ProgramFiles(x86)} "Git\cmd\git.exe"
    }
    if (-not [string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
        $KnownGitPaths += Join-Path $env:LOCALAPPDATA "Programs\Git\cmd\git.exe"
    }
    if (-not [string]::IsNullOrWhiteSpace($env:USERPROFILE)) {
        $KnownGitPaths += Join-Path $env:USERPROFILE "scoop\apps\git\current\cmd\git.exe"
    }
    if (-not [string]::IsNullOrWhiteSpace($env:ChocolateyInstall)) {
        $KnownGitPaths += Join-Path $env:ChocolateyInstall "bin\git.exe"
    }
    $KnownGit = $KnownGitPaths | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if ($KnownGit) { $Git = [pscustomobject]@{ Source = $KnownGit } }
}
if (-not $Git) { throw "Git nije pronađen. Potreban je Git for Windows; instalacija je zaustavljena prije promjena." }

# gh auth setup-git resolves git.exe through PATH. Keep this change process-local;
# do not modify the user's persistent Windows PATH.
$GitDirectory = Split-Path -Parent $Git.Source
if (($env:PATH -split ';') -notcontains $GitDirectory) {
    $env:PATH = "$GitDirectory;$env:PATH"
}

& $Gh.Source auth status
if ($LASTEXITCODE -ne 0) { throw "GitHub CLI nije prijavljen. Pokreni gh auth login pa ponovi instalaciju." }
& $Gh.Source auth setup-git
if ($LASTEXITCODE -ne 0) { throw "Nije moguće povezati Git vjerodajnice s GitHub CLI-jem." }

if ([string]::IsNullOrWhiteSpace($RelayRepository)) {
    $Owner = (& $Gh.Source api user --jq .login).Trim()
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($Owner)) { throw "Ne mogu odrediti GitHub korisničko ime." }
    $RelayRepository = "$Owner/eva-local-bridge"
}
if ($RelayRepository -notmatch '^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$') {
    throw "RelayRepository mora biti u obliku vlasnik/naziv."
}

$RepoCreatedByInstaller = $false
# Windows PowerShell 5.1 can turn native stderr into NativeCommandError when
# ErrorActionPreference is Stop. Temporarily allow capture so a missing repo
# can be distinguished from an actual gh failure by its exit code.
$SavedErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
$RepoJson = @(& $Gh.Source repo view $RelayRepository --json name,visibility 2>&1)
$RepoViewExitCode = $LASTEXITCODE
$ErrorActionPreference = $SavedErrorActionPreference
if ($RepoViewExitCode -ne 0) {
    & $Gh.Source repo create $RelayRepository --private --description "Private task relay for Slobodna EVA local bridge" --add-readme
    if ($LASTEXITCODE -ne 0) { throw "Ne mogu stvoriti privatni relay repozitorij." }
    $RepoCreatedByInstaller = $true
    $SavedErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $RepoJson = @(& $Gh.Source repo view $RelayRepository --json name,visibility 2>&1)
    $RepoViewExitCode = $LASTEXITCODE
    $ErrorActionPreference = $SavedErrorActionPreference
    if ($RepoViewExitCode -ne 0) { throw "Privatni relay repozitorij je stvoren, ali ga ne mogu ponovno provjeriti: $($RepoJson -join ' ')" }
}
$RepoInfo = ($RepoJson -join "`n") | ConvertFrom-Json
if ($RepoInfo.visibility -ne "private") {
    throw "Sigurnosno zaustavljanje: relay repozitorij mora biti PRIVATE. Nijedan zadatak nije poslan."
}

$Base = Join-Path $env:LOCALAPPDATA "EVA\LocalBridge"
$RelayPath = Join-Path $Base "relay"
$Logs = Join-Path $Base "logs"
New-Item -ItemType Directory -Force -Path $Base,$Logs | Out-Null

if (Test-Path -LiteralPath $RelayPath) {
    if (-not (Test-Path -LiteralPath (Join-Path $RelayPath ".git"))) {
        throw "Sigurnosno zaustavljanje: relay putanja već postoji, ali nije Git repozitorij. Nijedna datoteka nije obrisana. Pregledaj ili ručno premjesti: $RelayPath"
    }
    $ExistingRemote = & $Git.Source -C $RelayPath remote get-url origin
    if ($LASTEXITCODE -ne 0 -or $ExistingRemote.Trim() -ne "https://github.com/$RelayRepository.git") {
        throw "Sigurnosno zaustavljanje: postojeći relay Git repozitorij ne odgovara odabranom privatnom repozitoriju. Nijedna datoteka nije promijenjena."
    }
} else {
    & $Git.Source clone "https://github.com/$RelayRepository.git" $RelayPath
    if ($LASTEXITCODE -ne 0) { throw "Kloniranje privatnog relay repozitorija nije uspjelo." }
    $RelayWasClonedByInstaller = $true
}

function Initialize-RelayBranch([string]$Name) {
    $RemoteBranch = & $Git.Source -C $RelayPath ls-remote --heads origin "refs/heads/$Name"
    if ($LASTEXITCODE -ne 0) { throw "Ne mogu provjeriti relay granu $Name." }
    if ([string]::IsNullOrWhiteSpace(($RemoteBranch -join ""))) {
        if (-not ($RepoCreatedByInstaller -and $RelayWasClonedByInstaller)) {
            throw "Sigurnosno zaustavljanje: nedostaje relay grana $Name u već postojećem repozitoriju ili lokalnom klonu. Nijedna postojeća datoteka nije obrisana."
        }
        & $Git.Source -C $RelayPath switch --orphan $Name
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu pripremiti granu $Name." }
        Get-ChildItem -LiteralPath $RelayPath -Force | Where-Object { $_.Name -ne ".git" } |
            Remove-Item -Recurse -Force
        @"
# EVA Local Bridge — $Name

Privatni red zadataka. Ne stavljati lozinke, tokene, privatne datoteke ni osobne podatke.
"@ | Set-Content -LiteralPath (Join-Path $RelayPath "README.md") -Encoding utf8
        & $Git.Source -C $RelayPath add README.md
        & $Git.Source -C $RelayPath -c user.name="EVA Local Bridge" -c user.email="eva-local-bridge@users.noreply.github.com" commit -m "Initialize private $Name queue"
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu inicijalizirati granu $Name." }
        & $Git.Source -C $RelayPath push -u origin $Name
        if ($LASTEXITCODE -ne 0) { throw "Ne mogu poslati granu $Name na GitHub." }
    }
}

Initialize-RelayBranch "requests"
Initialize-RelayBranch "results"
# Versioned task queue/result branches are separate from the handoff event branch.
Initialize-RelayBranch "requests-v2"
Initialize-RelayBranch "results-v2"
& $Git.Source -C $RelayPath fetch origin
if ($LASTEXITCODE -ne 0) { throw "Ne mogu osvježiti relay grane." }
$LocalResultsBranch = & $Git.Source -C $RelayPath branch --list results
if ([string]::IsNullOrWhiteSpace(($LocalResultsBranch -join ""))) {
    & $Git.Source -C $RelayPath switch --track -c results origin/results
} else {
    & $Git.Source -C $RelayPath switch results
}
if ($LASTEXITCODE -ne 0) { throw "Ne mogu otvoriti granu results." }
& $Git.Source -C $RelayPath config user.name "EVA Local Bridge"
& $Git.Source -C $RelayPath config user.email "eva-local-bridge@users.noreply.github.com"

$InstalledAgent = Join-Path $Base "eva_local_bridge.py"
Copy-Item -LiteralPath $BridgeSource -Destination $InstalledAgent -Force
$Config = [ordered]@{
    project_root = $ProjectRoot
    relay_path = $RelayPath
    remote = "origin"
    requests_branch = "requests-v2"
    task_results_branch = "results-v2"
    events_branch = "results"
    poll_seconds = [Math]::Max(10, [Math]::Min(300, $PollSeconds))
    log_path = (Join-Path $Logs "bridge.log")
    lock_path = (Join-Path $Base "bridge.lock")
}
$ConfigPath = Join-Path $Base "bridge-config.json"
$Config | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $ConfigPath -Encoding utf8

& $Python -m py_compile $InstalledAgent
if ($LASTEXITCODE -ne 0) { throw "Provjera sintakse lokalnog posrednika nije prošla." }

$TaskName = "EVA Local Bridge"
$Arguments = '"' + $InstalledAgent + '" --config "' + $ConfigPath + '"'
$Action = New-ScheduledTaskAction -Execute $Pythonw -Argument $Arguments
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
$Settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description "Outbound-only, allowlisted task bridge for Slobodna EVA" -Force | Out-Null

if (-not $NoAutostart) {
    Start-ScheduledTask -TaskName $TaskName
}

Write-Host ""
Write-Host "EVA_LOCAL_BRIDGE_INSTALLED" -ForegroundColor Green
Write-Host "Privatni relay: $RelayRepository"
Write-Host "Lokalni servis: $Base"
Write-Host "Projekt: $ProjectRoot"
Write-Host "Raspored: pri prijavi korisnika, bez administratorskih ovlasti."
Write-Host ""
Write-Host "VAŽNO: u postavkama GitHub aplikacije povezane s ChatGPT-om omogući pristup privatnom repozitoriju $RelayRepository."
Write-Host "Ne šalji privatne datoteke, lozinke ili tokene kroz red zadataka."
