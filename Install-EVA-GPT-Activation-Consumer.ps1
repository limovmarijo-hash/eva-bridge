[CmdletBinding()]
param(
    [string]$RelayRepositoryUrl = "https://github.com/limovmarijo-hash/eva-local-bridge.git",
    [string]$Project4Root = "$env:USERPROFILE\EVA-Automation\Project4-SlobodnaEva",
    [string]$AutomationRoot = "$env:USERPROFILE\EVA-Automation",
    [string]$SourceRoot = (Join-Path $PSScriptRoot "project-4-eva-independence"),
    [ValidateRange(15,300)][int]$PollSeconds = 30,
    [switch]$RegisterScheduledTask,
    [switch]$StartConsumer,
    [switch]$RestartLocalBridge
)
$ErrorActionPreference = 'Stop'
$RelayRepositoryUrl = $RelayRepositoryUrl.TrimEnd('/')
$ExpectedRelayUrl = 'https://github.com/limovmarijo-hash/eva-local-bridge.git'
if ($RelayRepositoryUrl -ne $ExpectedRelayUrl) { throw 'Relay URL nije na unaprijed odobrenom privatnom repozitoriju.' }
if ($StartConsumer -and -not $RegisterScheduledTask) {
    $ExistingTask = Get-ScheduledTask -TaskName 'EVA - GPT Handoff Consumer' -ErrorAction SilentlyContinue
    if (-not $ExistingTask) { throw 'Za -StartConsumer najprije mora postojati zaseban consumer task.' }
}
if ($RegisterScheduledTask -and (Get-ScheduledTask -TaskName 'EVA - GPT Handoff Consumer' -ErrorAction SilentlyContinue)) {
    throw "Zadatak 'EVA - GPT Handoff Consumer' vec postoji; necu ga prepisati."
}
if ($RestartLocalBridge -and -not (Get-ScheduledTask -TaskName 'EVA Local Bridge' -ErrorAction SilentlyContinue)) {
    throw "Postojeci zadatak 'EVA Local Bridge' nije pronaden; ne mogu ga sigurno ponovno pokrenuti."
}
$Project4Root = (Resolve-Path -LiteralPath $Project4Root).Path
$AutomationRoot = (Resolve-Path -LiteralPath $AutomationRoot).Path
$SourceRoot = (Resolve-Path -LiteralPath $SourceRoot).Path
if (-not (Test-Path (Join-Path $Project4Root 'tests') -PathType Container)) {
    throw 'Project4Root nema tests direktorij; zaustavljam prije promjena.'
}
$Python = (Get-Command python.exe -ErrorAction Stop).Source
$Git = (Get-Command git.exe -ErrorAction Stop).Source
$BridgeInstallRoot = Join-Path $env:LOCALAPPDATA 'EVA\LocalBridge'
$InstalledBridge = Join-Path $BridgeInstallRoot 'eva_local_bridge.py'
$BridgeConfig = Join-Path $BridgeInstallRoot 'bridge-config.json'
if (-not (Test-Path $BridgeConfig -PathType Leaf) -or -not (Test-Path $InstalledBridge -PathType Leaf)) {
    throw 'Postojeca EVA Local Bridge instalacija nije pronadena; nista nije promijenjeno.'
}

$Files = @(
    'autonomous_cli.py',
    'autonomous_loop.py',
    'eva_agent.py',
    'development_handoff.py',
    'eva_local_bridge.py',
    'gpt_activation_consumer.py',
    'gpt_response_inbox.py'
)
foreach ($Name in $Files) {
    if (-not (Test-Path (Join-Path $SourceRoot $Name) -PathType Leaf)) {
        throw "Nedostaje izvorna datoteka $Name u $SourceRoot."
    }
}
$ActivationSource = Join-Path (Split-Path -Parent $SourceRoot) 'Start-Eva-HandoffActivation.ps1'
if (-not (Test-Path $ActivationSource -PathType Leaf)) {
    throw "Nedostaje $ActivationSource."
}

# Validate PowerShell syntax and Python syntax before touching installed files.
$Tokens = $null
$ParseErrors = $null
[System.Management.Automation.Language.Parser]::ParseFile(
    $ActivationSource, [ref]$Tokens, [ref]$ParseErrors
) | Out-Null
if ($ParseErrors.Count -gt 0) { throw "PowerShell aktivator nije sintakticki valjan: $($ParseErrors[0].Message)" }
foreach ($Name in $Files) {
    & $Python -c "import ast,pathlib,sys; ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'), filename=sys.argv[1])" (Join-Path $SourceRoot $Name)
    if ($LASTEXITCODE -ne 0) { throw "Python sintaksa nije valjana: $Name" }
}

$EvaHome = Join-Path $env:USERPROFILE '.eva'
$RelayClone = Join-Path $EvaHome 'gpt-activation-relay'
$ConfigPath = Join-Path $EvaHome 'gpt-activation-consumer.json'
$RunnerPath = Join-Path $EvaHome 'Run-GPT-Activation-Consumer.ps1'
$TaskName = 'EVA - GPT Handoff Consumer'
$Timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$BackupRoot = Join-Path $env:LOCALAPPDATA "EVA\InstallBackups\GPT-Handoff-$Timestamp"
New-Item -ItemType Directory -Force -Path $EvaHome,$BackupRoot | Out-Null

# Prepare relay without changing an existing remote or discarding local work.
if (-not (Test-Path (Join-Path $RelayClone '.git'))) {
    if (Test-Path $RelayClone) { throw "Relay putanja postoji, ali nije Git repozitorij: $RelayClone" }
    & $Git clone --branch results-v2 --single-branch $RelayRepositoryUrl $RelayClone
    if ($LASTEXITCODE -ne 0) { throw 'Kloniranje privatnog relay repozitorija nije uspjelo.' }
} else {
    $ExistingRemote = (& $Git -C $RelayClone remote get-url origin).Trim()
    if ($LASTEXITCODE -ne 0 -or $ExistingRemote -ne $RelayRepositoryUrl) {
        throw 'Postojeci consumer relay clone ima drugi origin; ne mijenjam ga.'
    }
    $Dirty = & $Git -C $RelayClone status --porcelain
    if ($LASTEXITCODE -ne 0 -or $Dirty) { throw 'Consumer relay clone ima lokalne promjene; ne diram ih.' }
    & $Git -C $RelayClone fetch --no-tags origin results-v2
    if ($LASTEXITCODE -ne 0) { throw 'Dohvat relay results grane nije uspio.' }
    & $Git -C $RelayClone switch results-v2 2>$null
    if ($LASTEXITCODE -ne 0) {
        & $Git -C $RelayClone switch -c results-v2 --track origin/results-v2
        if ($LASTEXITCODE -ne 0) { throw 'Ne mogu otvoriti lokalnu results-v2 granu.' }
    }
    & $Git -C $RelayClone pull --ff-only origin results-v2
    if ($LASTEXITCODE -ne 0) { throw 'Relay se ne moze sigurno fast-forward sinkronizirati.' }
}

# Back up every file that will be replaced; databases and existing task definitions are untouched.
$Targets = @()
foreach ($Name in $Files) {
    $Targets += [pscustomobject]@{
        Source = Join-Path $SourceRoot $Name
        Destination = Join-Path $Project4Root $Name
    }
}
$Targets += [pscustomobject]@{
    Source = Join-Path $SourceRoot 'eva_local_bridge.py'
    Destination = $InstalledBridge
}
$Targets += [pscustomobject]@{
    Source = $ActivationSource
    Destination = Join-Path $AutomationRoot 'Start-Eva-HandoffActivation.ps1'
}
foreach ($Target in $Targets) {
    if (Test-Path $Target.Destination -PathType Leaf) {
        $SafeName = ($Target.Destination -replace '[:\\/]', '_')
        $Backup = Join-Path $BackupRoot $SafeName
        if (Test-Path $Backup) { throw "Backup collision: $Backup" }
        Copy-Item -LiteralPath $Target.Destination -Destination $Backup
    }
}
foreach ($Target in $Targets) {
    $Parent = Split-Path -Parent $Target.Destination
    New-Item -ItemType Directory -Force -Path $Parent | Out-Null
    $Temporary = $Target.Destination + '.eva-install-tmp'
    Copy-Item -LiteralPath $Target.Source -Destination $Temporary -Force
    Move-Item -LiteralPath $Temporary -Destination $Target.Destination -Force
}
if (Test-Path $ConfigPath -PathType Leaf) {
    Copy-Item -LiteralPath $ConfigPath -Destination (Join-Path $BackupRoot 'gpt-activation-consumer.json')
}

$config = @{
    relay_repo = $RelayClone
    remote = 'origin'
    results_branch = 'results-v2'
    state_file = (Join-Path $EvaHome 'gpt-activation-state.json')
    prompt_file = (Join-Path $EvaHome 'gpt-handoff-prompt.txt')
    activation_script = (Join-Path $AutomationRoot 'Start-Eva-HandoffActivation.ps1')
    lock_file = (Join-Path $EvaHome 'gpt-activation-consumer.lock')
    log_file = (Join-Path $EvaHome 'gpt-activation-consumer.log')
    poll_seconds = $PollSeconds
}
$ConfigJson = $config | ConvertTo-Json -Depth 5
[System.IO.File]::WriteAllText($ConfigPath, $ConfigJson, (New-Object System.Text.UTF8Encoding($false)))

$runner = @'
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath '__PROJECT4__'
while ($true) {
    & '__PYTHON__' '__CONSUMER__' --config '__CONFIG__'
    $code = $LASTEXITCODE
    if ($code -eq 3) { Start-Sleep -Seconds 30; continue }
    Start-Sleep -Seconds __POLL__
}
'@
$runner = $runner.Replace('__PROJECT4__', $Project4Root.Replace("'","''"))
$runner = $runner.Replace('__PYTHON__', $Python.Replace("'","''"))
$runner = $runner.Replace('__CONSUMER__', (Join-Path $Project4Root 'gpt_activation_consumer.py').Replace("'","''"))
$runner = $runner.Replace('__CONFIG__', $ConfigPath.Replace("'","''"))
$runner = $runner.Replace('__POLL__', [string]$PollSeconds)
Set-Content -LiteralPath $RunnerPath -Value $runner -Encoding UTF8

# Validate the installed copies after backup and replacement.
foreach ($Name in $Files) {
    & $Python -c "import ast,pathlib,sys; ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'), filename=sys.argv[1])" (Join-Path $Project4Root $Name)
    if ($LASTEXITCODE -ne 0) { throw "Instalirana Python datoteka nije valjana: $Name. Sigurnosne kopije: $BackupRoot" }
}
& $Python -c "import ast,pathlib,sys; ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'), filename=sys.argv[1])" $InstalledBridge
if ($LASTEXITCODE -ne 0) { throw "Instalirani Local Bridge nije valjan. Sigurnosne kopije: $BackupRoot" }

if ($RegisterScheduledTask) {
    $Action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + $RunnerPath + '"')
    $Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
    $Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
    $Settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -StartWhenAvailable
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description 'Consumes verified EVA GPT handoff events; separate from existing EVA activation and Local Bridge tasks.' | Out-Null
}
if ($RestartLocalBridge) {
    $BridgeTask = Get-ScheduledTask -TaskName 'EVA Local Bridge' -ErrorAction Stop
    if ($BridgeTask.State -eq 'Running') { Stop-ScheduledTask -TaskName 'EVA Local Bridge'; Start-Sleep -Seconds 2 }
    Start-ScheduledTask -TaskName 'EVA Local Bridge'
}
if ($StartConsumer) {
    $Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
    Start-ScheduledTask -TaskName $TaskName
}
Write-Host 'EVA_GPT_HANDOFF_FILES_INSTALLED'
Write-Host "Backup: $BackupRoot"
Write-Host "Project 4: $Project4Root"
Write-Host "Consumer config: $ConfigPath"
Write-Host "Consumer task registered: $([bool](Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue))"
Write-Host "Local Bridge restarted: $([bool]$RestartLocalBridge)"
Write-Host 'Existing EVA activation task and its schedule were not changed.'
Write-Host 'No database, model, credential, or relay repository configuration was modified.'
