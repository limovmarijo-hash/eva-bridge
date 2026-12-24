[CmdletBinding()]
param(
  [string]$RelayRepositoryUrl = "https://github.com/limovmarijo-hash/eva-local-bridge.git",
  [string]$Project4Root = "$env:USERPROFILE\EVA-Automation\Project4-SlobodnaEva",
  [string]$AutomationRoot = "$env:USERPROFILE\EVA-Automation",
  [ValidateRange(15,300)][int]$PollSeconds = 30
)
$ErrorActionPreference = 'Stop'
$Python = (Get-Command python.exe -ErrorAction Stop).Source
$Git = (Get-Command git.exe -ErrorAction Stop).Source
$Consumer = Join-Path $Project4Root 'gpt_activation_consumer.py'
$Activation = Join-Path $AutomationRoot 'Start-Eva-HandoffActivation.ps1'
if (-not (Test-Path $Consumer)) { throw "Nedostaje consumer: $Consumer. Najprije sinkroniziraj Project 4 granu." }
if (-not (Test-Path $Activation)) { throw "Nedostaje zasebni GPT aktivator: $Activation." }

$EvaHome = Join-Path $env:USERPROFILE '.eva'
$RelayClone = Join-Path $EvaHome 'gpt-activation-relay'
$ConfigPath = Join-Path $EvaHome 'gpt-activation-consumer.json'
$RunnerPath = Join-Path $EvaHome 'Run-GPT-Activation-Consumer.ps1'
New-Item -ItemType Directory -Force -Path $EvaHome | Out-Null

if (-not (Test-Path (Join-Path $RelayClone '.git'))) {
  if (Test-Path $RelayClone) { throw "Putanja postoji, ali nije Git repozitorij: $RelayClone" }
  & $Git clone --branch results --single-branch $RelayRepositoryUrl $RelayClone
  if ($LASTEXITCODE -ne 0) { throw 'Kloniranje privatnog relay repozitorija nije uspjelo.' }
} else {
  & $Git -C $RelayClone remote set-url origin $RelayRepositoryUrl
  if ($LASTEXITCODE -ne 0) { throw 'Ne mogu postaviti relay remote.' }
  & $Git -C $RelayClone fetch origin results
  if ($LASTEXITCODE -ne 0) { throw 'Ne mogu dohvatiti relay results granu.' }
  & $Git -C $RelayClone switch results 2>$null
  if ($LASTEXITCODE -ne 0) {
    & $Git -C $RelayClone switch -c results --track origin/results
    if ($LASTEXITCODE -ne 0) { throw 'Ne mogu postaviti lokalnu results granu.' }
  }
  & $Git -C $RelayClone pull --ff-only origin results
  if ($LASTEXITCODE -ne 0) { throw 'Relay nije moguće sigurno fast-forward sinkronizirati.' }
}

$config = @{
  relay_repo = $RelayClone
  remote = 'origin'
  state_file = (Join-Path $EvaHome 'gpt-activation-state.json')
  prompt_file = (Join-Path $EvaHome 'gpt-handoff-prompt.txt')
  activation_script = $Activation
  lock_file = (Join-Path $EvaHome 'gpt-activation-consumer.lock')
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
$runner = $runner.Replace('__CONSUMER__', $Consumer.Replace("'","''"))
$runner = $runner.Replace('__CONFIG__', $ConfigPath.Replace("'","''"))
$runner = $runner.Replace('__POLL__', [string]$PollSeconds)
Set-Content -LiteralPath $RunnerPath -Value $runner -Encoding UTF8

$TaskName = 'EVA - GPT Handoff Consumer'
$Action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + $RunnerPath + '"')
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$Settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -StartWhenAvailable
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description 'Consumes privacy-filtered EVA completion events and initiates a fresh ChatGPT UI handoff. Separate from the existing EVA activation task.' -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host 'EVA_GPT_ACTIVATION_CONSUMER_INSTALLED'
Write-Host "New task: $TaskName"
Write-Host "Config: $ConfigPath"
Write-Host 'Existing EVA - ChatGPT automatic activation task was not changed.'
Write-Host 'The consumer records submission attempts, not assistant responses. It never retries an uncertain claimed event automatically.'
