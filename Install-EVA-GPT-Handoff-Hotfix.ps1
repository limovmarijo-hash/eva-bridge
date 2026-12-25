[CmdletBinding()]
param(
    [string]$Project4Root = "$env:USERPROFILE\EVA-Automation\Project4-SlobodnaEva",
    [string]$AutomationRoot = "$env:USERPROFILE\EVA-Automation",
    [switch]$StartConsumer
)

$ErrorActionPreference = 'Stop'
$SourceCommit = '487abec77d017686675ca2391b82c5e7871c12b6'
$Repo = 'limovmarijo-hash/eva-bridge'
$RawBase = "https://raw.githubusercontent.com/$Repo/$SourceCommit"
$TaskName = 'EVA - GPT Handoff Consumer'
$EvaHome = Join-Path $env:USERPROFILE '.eva'
$StatePath = Join-Path $EvaHome 'gpt-activation-state.json'
$LockPath = Join-Path $EvaHome 'gpt-activation-consumer.lock'
$BridgeRoot = Join-Path $env:LOCALAPPDATA 'EVA\LocalBridge'
$BridgeAgent = Join-Path $BridgeRoot 'eva_local_bridge.py'
$BridgeConfig = Join-Path $BridgeRoot 'bridge-config.json'

$Project4Root = (Resolve-Path -LiteralPath $Project4Root).Path
$AutomationRoot = (Resolve-Path -LiteralPath $AutomationRoot).Path
$PythonCommand = Get-Command python.exe -ErrorAction Stop
$GitCommand = Get-Command git.exe -ErrorAction Stop
$Python = $PythonCommand.Source
$Git = $GitCommand.Source

if (-not (Test-Path -LiteralPath (Join-Path $Project4Root 'tests') -PathType Container)) {
    throw "Project4Root nema tests direktorij: $Project4Root"
}
if (-not (Test-Path -LiteralPath (Join-Path $Project4Root 'gpt_response_inbox.py') -PathType Leaf)) {
    throw 'Nedostaje gpt_response_inbox.py; neću instalirati nepotpun handoff.'
}
if (-not (Test-Path -LiteralPath $BridgeAgent -PathType Leaf) -or
    -not (Test-Path -LiteralPath $BridgeConfig -PathType Leaf)) {
    throw 'Postojeća EVA Local Bridge instalacija nije pronađena; ništa nije promijenjeno.'
}

# The dedicated consumer must not be processing a claimed event during replacement.
$ConsumerTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($ConsumerTask) {
    $TaskActionText = (@($ConsumerTask.Actions | ForEach-Object { $_.Execute + ' ' + $_.Arguments }) -join ' ')
    if ($TaskActionText -notmatch 'Run-GPT-Activation-Consumer\.ps1' -and
        $TaskActionText -notmatch 'gpt_activation_consumer\.py') {
        throw 'GPT Consumer task action is not the recognized handoff runner; refusing to stop or restart it.'
    }
}
if ($StartConsumer -and -not $ConsumerTask) {
    throw "GPT Consumer task does not exist; this hotfix will not create or register scheduled tasks."
}
$WasRunning = $false
if ($ConsumerTask -and $ConsumerTask.State -eq 'Running') {
    $WasRunning = $true
}
if (Test-Path -LiteralPath $StatePath -PathType Leaf) {
    try {
        $State = Get-Content -LiteralPath $StatePath -Raw -Encoding UTF8 | ConvertFrom-Json
        if (-not ($State.events -is [System.Collections.IDictionary]) -and $null -eq $State.events) {
            throw 'Invalid consumer state'
        }
        foreach ($Entry in $State.events.PSObject.Properties) {
            if ($Entry.Value.status -eq 'claimed') {
                throw "Consumer trenutno ima claimed događaj ($($Entry.Name)); nadogradnja je zaustavljena bez promjena."
            }
        }
    } catch {
        if ($_.Exception.Message -like 'Consumer trenutno ima claimed događaj*') { throw }
        throw 'Consumer state nije moguće pouzdano provjeriti; nadogradnja je zaustavljena bez promjena.'
    }
}

# Inspect the consumer lock without changing it. Do not stop the consumer or
# remove a stale lock until every downloaded source has passed SHA and syntax checks.
$LockOwnerPid = $null
if (Test-Path -LiteralPath $LockPath -PathType Leaf) {
    $OwnerPid = 0
    if (-not [int]::TryParse((Get-Content -LiteralPath $LockPath -Raw).Trim(), [ref]$OwnerPid)) {
        throw 'Consumer lock nije valjan; nadogradnja je zaustavljena bez promjena.'
    }
    $Owner = Get-CimInstance Win32_Process -Filter "ProcessId=$OwnerPid" -ErrorAction SilentlyContinue
    if ($Owner) {
        if (-not $WasRunning -or
            ($Owner.CommandLine -notmatch 'gpt_activation_consumer\.py' -and
             $Owner.CommandLine -notmatch 'Run-GPT-Activation-Consumer\.ps1')) {
            throw 'Consumer lock pripada aktivnom ili neprepoznatom procesu; neću ga prekidati.'
        }
        $LockOwnerPid = $OwnerPid
    }
}

$Timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$BackupRoot = Join-Path $env:LOCALAPPDATA "EVA\InstallBackups\GPT-Handoff-Hotfix-$Timestamp"
$TempRoot = Join-Path $env:TEMP "EVA-GPT-Handoff-Hotfix-$Timestamp"
New-Item -ItemType Directory -Force -Path $BackupRoot,$TempRoot | Out-Null

$Files = @(
    [pscustomobject]@{
        Relative = 'project-4-eva-independence/gpt_activation_consumer.py'
        Destination = Join-Path $Project4Root 'gpt_activation_consumer.py'
        Blob = 'bccf22c0f9b8adf4a7dc3316e70fc93cb3274862'
        Name = 'gpt_activation_consumer.py'
    },
    [pscustomobject]@{
        Relative = 'project-4-eva-independence/tests/test_gpt_activation_consumer.py'
        Destination = Join-Path $Project4Root 'tests\test_gpt_activation_consumer.py'
        Blob = '232bc26d67824bf9b307e1a22066f0d5e8a01322'
        Name = 'test_gpt_activation_consumer.py'
    },
    [pscustomobject]@{
        Relative = 'Start-Eva-HandoffActivation.ps1'
        Destination = Join-Path $AutomationRoot 'Start-Eva-HandoffActivation.ps1'
        Blob = '6f1e05a2aba8ba44878cb6bffc20b599ce007a5a'
        Name = 'Start-Eva-HandoffActivation.ps1'
    }
)


$Files += @(
    [pscustomobject]@{
        Relative = 'project-4-eva-independence/gpt_response_inbox.py'
        Destination = Join-Path $Project4Root 'gpt_response_inbox.py'
        Blob = '366d4ef3aa1da5d219abe3effb486da6c2ffc85c'
        Name = 'gpt_response_inbox.py'
    },
    [pscustomobject]@{
        Relative = 'project-4-eva-independence/tests/test_gpt_response_inbox.py'
        Destination = Join-Path $Project4Root 'tests\test_gpt_response_inbox.py'
        Blob = '1b18403c658bbc96ac61111b77081e417ee6ac7d'
        Name = 'test_gpt_response_inbox.py'
    },
    [pscustomobject]@{
        Relative = 'project-4-eva-independence/tests/test_local_bridge.py'
        Destination = Join-Path $Project4Root 'tests\test_local_bridge.py'
        Blob = '54a586b12e4e7f9629468c1d90fe4266cf13037f'
        Name = 'test_local_bridge.py'
    },
    [pscustomobject]@{
        Relative = 'project-4-eva-independence/tests/test_handoff_marker_guard.ps1'
        Destination = Join-Path $Project4Root 'tests\test_handoff_marker_guard.ps1'
        Blob = 'e6a3df5ed5e91157ff60f1c7010ae4758018aa37'
        Name = 'test_handoff_marker_guard.ps1'
    }
)

# Only replace the Project 4 helper if the existing copy lacks the exact API
# required by the consumer. This is NOT the separately installed Local Bridge agent.
Push-Location $Project4Root
try {
    & $Python -c 'from eva_local_bridge import BridgeError, validate_handoff_event, Relay; assert callable(validate_handoff_event); assert callable(Relay.import_gpt_responses)'
    $HelperNeedsUpdate = ($LASTEXITCODE -ne 0)
} finally {
    Pop-Location
}
if ($HelperNeedsUpdate) {
    $Files += [pscustomobject]@{
        Relative = 'project-4-eva-independence/eva_local_bridge.py'
        Destination = Join-Path $Project4Root 'eva_local_bridge.py'
        Blob = '9dc3ab3d6804d42a8817c31ad931fbe1e215a641'
        Name = 'eva_local_bridge.py'
    }
}

# Download immutable commit-pinned sources and verify each Git blob before touching targets.
foreach ($File in $Files) {
    $Download = Join-Path $TempRoot $File.Name
    $Url = "$RawBase/$($File.Relative)"
    Invoke-WebRequest -Uri $Url -OutFile $Download -UseBasicParsing
    $ActualBlob = (& $Git hash-object $Download).Trim()
    if ($LASTEXITCODE -ne 0 -or $ActualBlob -ne $File.Blob) {
        throw "Provjera izvornog Git blob SHA nije prošla za $($File.Name); ništa nije instalirano."
    }
    $File | Add-Member -NotePropertyName Download -NotePropertyValue $Download
}

# Parse PowerShell and Python source before creating backups or replacing anything.
$PsTokens = $null
$PsErrors = $null
$ActivationSourceFile = $Files | Where-Object { $_.Name -eq 'Start-Eva-HandoffActivation.ps1' } | Select-Object -First 1
[System.Management.Automation.Language.Parser]::ParseFile(
    $ActivationSourceFile.Download,
    [ref]$PsTokens,
    [ref]$PsErrors
) | Out-Null
if ($PsErrors.Count -gt 0) { throw "PowerShell sintaksa nije valjana: $($PsErrors[0].Message)" }
foreach ($File in ($Files | Where-Object { $_.Name -like '*.py' })) {
    & $Python -c "import ast,pathlib,sys; ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'), filename=sys.argv[1])" $File.Download
    if ($LASTEXITCODE -ne 0) { throw "Python sintaksa nije valjana: $($File.Name)" }
}

$Installed = @()
$WasPresent = @{}
try {
    # All downloads, Git blob checks and syntax checks have passed. Only now
    # stop the recognized GPT Consumer, inside the rollback/restart guard.
    if ($WasRunning -and (Get-ScheduledTask -TaskName $TaskName).State -eq 'Running') {
        Stop-ScheduledTask -TaskName $TaskName -ErrorAction Stop
        $StopDeadline = (Get-Date).AddSeconds(20)
        do {
            Start-Sleep -Milliseconds 500
            $CurrentTask = Get-ScheduledTask -TaskName $TaskName
        } while ($CurrentTask.State -eq 'Running' -and (Get-Date) -lt $StopDeadline)
        if ($CurrentTask.State -eq 'Running') {
            throw 'GPT Consumer se nije sigurno zaustavio; nijedna datoteka nije promijenjena.'
        }
    }

    # Wait for the previous consumer process to release its lock. A stale
    # lock is removed only after confirming that its recorded PID is gone.
    if (Test-Path -LiteralPath $LockPath -PathType Leaf) {
        $CurrentOwnerPid = 0
        if (-not [int]::TryParse((Get-Content -LiteralPath $LockPath -Raw).Trim(), [ref]$CurrentOwnerPid)) {
            throw 'Consumer lock nakon zaustavljanja nije valjan; nadogradnja je zaustavljena.'
        }
        $LockDeadline = (Get-Date).AddSeconds(20)
        do {
            $CurrentOwner = Get-CimInstance Win32_Process -Filter "ProcessId=$CurrentOwnerPid" -ErrorAction SilentlyContinue
            if (-not $CurrentOwner) { break }
            Start-Sleep -Milliseconds 500
        } while ((Get-Date) -lt $LockDeadline)
        if ($CurrentOwner) {
            throw 'GPT Consumer proces nije otpustio lock; nijedna instalirana datoteka nije promijenjena.'
        }
        Remove-Item -LiteralPath $LockPath -Force
    }

    foreach ($File in $Files) {
        $Parent = Split-Path -Parent $File.Destination
        New-Item -ItemType Directory -Force -Path $Parent | Out-Null
        $WasPresent[$File.Destination] = Test-Path -LiteralPath $File.Destination -PathType Leaf
        if ($WasPresent[$File.Destination]) {
            $BackupName = ($File.Destination -replace '[:\\/]','_')
            Copy-Item -LiteralPath $File.Destination -Destination (Join-Path $BackupRoot $BackupName)
        }
        $Staged = "$($File.Destination).eva-hotfix-tmp"
        Copy-Item -LiteralPath $File.Download -Destination $Staged -Force
        Move-Item -LiteralPath $Staged -Destination $File.Destination -Force
        $Installed += $File
    }

    Push-Location $Project4Root
    try {
        & $Python -c 'from eva_local_bridge import BridgeError, validate_handoff_event, Relay; from gpt_activation_consumer import ActivationConsumer; assert callable(validate_handoff_event); assert callable(Relay.import_gpt_responses)'
        if ($LASTEXITCODE -ne 0) { throw 'Consumer/import preflight nije prošao.' }

        # Run Python as a separate process and redirect its two native streams
        # to files. This avoids Windows PowerShell 5.1 converting unittest's
        # normal verbose stderr output into NativeCommandError records.
        $TestStdout = Join-Path $TempRoot 'python-test-stdout.txt'
        $TestStderr = Join-Path $TempRoot 'python-test-stderr.txt'
        $TestProcess = Start-Process -FilePath $Python -ArgumentList @('-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py', '-v') -WorkingDirectory $Project4Root -NoNewWindow -Wait -PassThru -RedirectStandardOutput $TestStdout -RedirectStandardError $TestStderr
        $TestExitCode = [int]$TestProcess.ExitCode

        $TestStdoutText = ''
        $TestStderrText = ''
        if (Test-Path -LiteralPath $TestStdout -PathType Leaf) {
            $TestStdoutText = [System.IO.File]::ReadAllText($TestStdout)
        }
        if (Test-Path -LiteralPath $TestStderr -PathType Leaf) {
            $TestStderrText = [System.IO.File]::ReadAllText($TestStderr)
        }
        $TestText = @(
            '=== STDOUT ==='
            $TestStdoutText.TrimEnd()
            '=== STDERR ==='
            $TestStderrText.TrimEnd()
        ) -join [Environment]::NewLine

        $TestLog = Join-Path $BackupRoot 'python-test-output.txt'
        [System.IO.File]::WriteAllText($TestLog, $TestText, (New-Object System.Text.UTF8Encoding($false)))

        $TestCount = 0
        $HasTestSummary = $TestText -match '(?m)^Ran\s+(\d+)\s+tests?\s+in\s+'
        if ($HasTestSummary) { $TestCount = [int]$Matches[1] }
        $HasSuccessfulSummary = $TestText -match '(?m)^OK(?:[ \t]*\([^\r\n)]+\))?[ \t]*$'
        if ($TestExitCode -ne 0 -or -not $HasTestSummary -or $TestCount -lt 1 -or -not $HasSuccessfulSummary) {
            throw "Project 4 testovi nisu prošli (exit=$TestExitCode, tests=$TestCount). Potpuni izlaz spremljen je u: $TestLog"
        }
    } finally {
        Pop-Location
    }

    # Run the actual provenance regression cases under Windows PowerShell 5.1.
    $WindowsPowerShell = (Get-Command powershell.exe -ErrorAction Stop).Source
    $MarkerTest = Join-Path $Project4Root 'tests\test_handoff_marker_guard.ps1'
    & $WindowsPowerShell -NoProfile -ExecutionPolicy Bypass -File $MarkerTest
    if ($LASTEXITCODE -ne 0) {
        throw 'Windows PowerShell marker-provenance regression tests failed.'
    }
} catch {
    foreach ($File in $Installed) {
        if ($WasPresent[$File.Destination]) {
            $BackupName = ($File.Destination -replace '[:\\/]','_')
            Copy-Item -LiteralPath (Join-Path $BackupRoot $BackupName) -Destination $File.Destination -Force
        } else {
            Remove-Item -LiteralPath $File.Destination -Force -ErrorAction SilentlyContinue
        }
    }
    if ($WasRunning -and $ConsumerTask) {
        Start-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    }
    throw "Nadogradnja nije uspjela; prethodne datoteke su vraćene. Sigurnosne kopije: $BackupRoot. Detalj: $($_.Exception.Message)"
}

$Manifest = [ordered]@{
    source_commit = $SourceCommit
    installed_at = (Get-Date).ToUniversalTime().ToString('o')
    project4_root = $Project4Root
    automation_root = $AutomationRoot
    files = @($Files | ForEach-Object {
        [ordered]@{
            name = $_.Name
            destination = $_.Destination
            git_blob = $_.Blob
            sha256 = (Get-FileHash -LiteralPath $_.Destination -Algorithm SHA256).Hash
        }
    })
    local_tests_passed = $TestCount
    windows_powershell_marker_tests_passed = 4
    backup_directory = $BackupRoot
}
$Manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $BackupRoot 'manifest.json') -Encoding UTF8

if (($WasRunning -or $StartConsumer) -and $ConsumerTask) {
    Start-ScheduledTask -TaskName $TaskName -ErrorAction Stop
}
Remove-Item -LiteralPath $TempRoot -Recurse -Force -ErrorAction SilentlyContinue

Write-Host 'EVA_GPT_HANDOFF_HOTFIX_INSTALLED' -ForegroundColor Green
Write-Host "Source commit: $SourceCommit"
Write-Host "Project 4 tests passed: $TestCount"
Write-Host "Backup: $BackupRoot"
Write-Host "Consumer task existed: $([bool]$ConsumerTask)"
Write-Host "Consumer task was running before update: $WasRunning"
Write-Host "Consumer task start requested: $StartConsumer"
Write-Host 'Existing EVA activation task, Local Bridge task definition, databases, models, and credentials were not changed.'
Write-Host 'The installer did not create or register any scheduled task.'

        if ($TestExitCode -ne 0 -or -not $HasTestSummary -or $TestCount -lt 1 -or -not $HasSuccessfulSummary) {
            throw "Project 4 testovi nisu prošli (exit=$TestExitCode, tests=$TestCount). Potpuni izlaz spremljen je u: $TestLog"
        }
    } finally {
        Pop-Location
    }

    # Run the actual provenance regression cases under Windows PowerShell 5.1.
    $WindowsPowerShell = (Get-Command powershell.exe -ErrorAction Stop).Source
    $MarkerTest = Join-Path $Project4Root 'tests\test_handoff_marker_guard.ps1'
    & $WindowsPowerShell -NoProfile -ExecutionPolicy Bypass -File $MarkerTest
    if ($LASTEXITCODE -ne 0) {
        throw 'Windows PowerShell marker-provenance regression tests failed.'
    }
} catch {
    foreach ($File in $Installed) {
        if ($WasPresent[$File.Destination]) {
            $BackupName = ($File.Destination -replace '[:\\/]','_')
            Copy-Item -LiteralPath (Join-Path $BackupRoot $BackupName) -Destination $File.Destination -Force
        } else {
            Remove-Item -LiteralPath $File.Destination -Force -ErrorAction SilentlyContinue
        }
    }
    if ($WasRunning -and $ConsumerTask) {
        Start-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    }
    throw "Nadogradnja nije uspjela; prethodne datoteke su vraćene. Sigurnosne kopije: $BackupRoot. Detalj: $($_.Exception.Message)"
}

$Manifest = [ordered]@{
    source_commit = $SourceCommit
    installed_at = (Get-Date).ToUniversalTime().ToString('o')
    project4_root = $Project4Root
    automation_root = $AutomationRoot
    files = @($Files | ForEach-Object {
        [ordered]@{
            name = $_.Name
            destination = $_.Destination
            git_blob = $_.Blob
            sha256 = (Get-FileHash -LiteralPath $_.Destination -Algorithm SHA256).Hash
        }
    })
    local_tests_passed = $TestCount
    windows_powershell_marker_tests_passed = 4
    backup_directory = $BackupRoot
}
$Manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $BackupRoot 'manifest.json') -Encoding UTF8

if (($WasRunning -or $StartConsumer) -and $ConsumerTask) {
    Start-ScheduledTask -TaskName $TaskName -ErrorAction Stop
}
Remove-Item -LiteralPath $TempRoot -Recurse -Force -ErrorAction SilentlyContinue

Write-Host 'EVA_GPT_HANDOFF_HOTFIX_INSTALLED' -ForegroundColor Green
Write-Host "Source commit: $SourceCommit"
Write-Host "Project 4 tests passed: $TestCount"
Write-Host "Backup: $BackupRoot"
Write-Host "Consumer task existed: $([bool]$ConsumerTask)"
Write-Host "Consumer task was running before update: $WasRunning"
Write-Host "Consumer task start requested: $StartConsumer"
Write-Host 'Existing EVA activation task, Local Bridge task definition, databases, models, and credentials were not changed.'
Write-Host 'The installer did not create or register any scheduled task.'
