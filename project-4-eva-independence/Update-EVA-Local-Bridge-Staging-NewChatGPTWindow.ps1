[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Base = Join-Path $env:LOCALAPPDATA "EVA\LocalBridge-Staging"
$ProjectRoot = Join-Path $HOME "EVA-Automation\Project4-SlobodnaEva"
$TaskName = "EVA Local Bridge (Staging)"
$PythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
$GitCommand = Get-Command git.exe -ErrorAction SilentlyContinue
if (-not (Test-Path -LiteralPath (Join-Path $Base ".eva-staging-marker") -PathType Leaf)) {
    throw "Staging marker nije pronađen. Postojeći Bridge nije promijenjen."
}
if (-not (Test-Path -LiteralPath $ProjectRoot -PathType Container)) {
    throw "Project 4 direktorij nije pronađen. Postojeći Bridge nije promijenjen."
}
if (-not $PythonCommand -or -not $GitCommand) {
    throw "Potrebni su python.exe i git.exe. Postojeći Bridge nije promijenjen."
}
$Python = $PythonCommand.Source
$Git = $GitCommand.Source

# Immutable, reviewed commit containing the combined new-window + existing text/Enter flow.
$SourceCommit = "cd751fb8e97264f9cb054e8222f2abe442a20efc"
$Files = @(
    @{ Name = "bridge_capabilities.py"; Path = "bridge_capabilities.py"; BlobSha = "982c78f03b04ea4ee9d27e9d69f41ec2fd8aca05" },
    @{ Name = "eva_local_bridge.py"; Path = "eva_local_bridge.py"; BlobSha = "0287cce110fa6ce7612a06cdca91cc58b954a4ab" },
    @{ Name = "test_bridge_capabilities.py"; Path = "tests/test_bridge_capabilities.py"; BlobSha = "45298f759d00df02dd593883303b43d3d3ae0dcb" },
    @{ Name = "test_local_bridge.py"; Path = "tests/test_local_bridge.py"; BlobSha = "5f8c5a30a2292610850613e5d903661032c327e1" },
    @{ Name = "development_handoff.py"; Path = "development_handoff.py"; BlobSha = "0a10d6aa15f5deed68f7b9793165a18798db25a0" }
)

$Work = Join-Path $env:TEMP ("eva-staging-update-" + [Guid]::NewGuid().ToString("N"))
$Backup = Join-Path $Base ("Backups\NewChatGPTWindow-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
New-Item -ItemType Directory -Force -Path $Work,$Backup | Out-Null
$Changed = @()
$PreviousPythonPath = $env:PYTHONPATH
try {
    foreach ($item in $Files) {
        $target = Join-Path $Work $item.Name
        $url = "https://raw.githubusercontent.com/limovmarijo-hash/eva-bridge/$SourceCommit/project-4-eva-independence/$($item.Path)"
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $target
        if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
            throw "Preuzimanje $($item.Name) nije uspjelo."
        }
        $actual = (& $Git hash-object $target).Trim()
        if ($LASTEXITCODE -ne 0 -or $actual -ne $item.BlobSha) {
            throw "SHA provjera datoteke $($item.Name) nije prošla."
        }
    }

    foreach ($name in @("bridge_capabilities.py","eva_local_bridge.py")) {
        $destination = Join-Path $Base $name
        if (-not (Test-Path -LiteralPath $destination -PathType Leaf)) {
            throw "Nedostaje postojeća staging datoteka: $name"
        }
        Copy-Item -LiteralPath $destination -Destination (Join-Path $Backup $name)
        Copy-Item -LiteralPath (Join-Path $Work $name) -Destination $destination -Force
        $Changed += $name
    }

    $env:PYTHONPATH = $Base
    & $Python -m py_compile (Join-Path $Base "eva_local_bridge.py") (Join-Path $Base "bridge_capabilities.py")
    if ($LASTEXITCODE -ne 0) { throw "Python compile provjera nije prošla." }
    foreach ($testName in @("test_bridge_capabilities.py", "test_local_bridge.py")) {
        $TestPath = Join-Path $Work $testName
        & $Python $TestPath
        if ($LASTEXITCODE -ne 0) { throw "Testovi nisu prošli: $testName" }
    }

    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
    if ($task.State -eq "Running") {
        Stop-ScheduledTask -TaskName $TaskName
        Start-Sleep -Seconds 2
    }
    Start-ScheduledTask -TaskName $TaskName
    Start-Sleep -Seconds 2
    $state = (Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop).State
    if ($state -ne "Running") { throw "Staging Bridge nije potvrđen kao Running nakon restarta." }

    Write-Host ""
    Write-Host "EVA_NEW_CHATGPT_WINDOW_ACTION_INSTALLED" -ForegroundColor Green
    Write-Host "Source commit: $SourceCommit"
    Write-Host "Backup: $Backup"
    Write-Host "Staging task: $state"
    Write-Host "Existing Chrome windows were not closed or modified by this installer."
}
catch {
    foreach ($name in $Changed) {
        $destination = Join-Path $Base $name
        $saved = Join-Path $Backup $name
        if (Test-Path -LiteralPath $saved -PathType Leaf) {
            Copy-Item -LiteralPath $saved -Destination $destination -Force
        }
    }
    try {
        $rollbackTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
        if ($rollbackTask.State -ne "Running") { Start-ScheduledTask -TaskName $TaskName }
    } catch { }
    throw
}
finally {
    if ($null -eq $PreviousPythonPath) { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
    else { $env:PYTHONPATH = $PreviousPythonPath }
    Remove-Item -LiteralPath $Work -Recurse -Force -ErrorAction SilentlyContinue
}
