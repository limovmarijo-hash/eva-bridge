[CmdletBinding()]
param(
    [string[]]$Models = @("qwen2.5:0.5b", "qwen2.5:1.5b", "qwen3:1.7b"),
    [string]$BaseUrl = "http://127.0.0.1:11434",
    [double]$MinimumFreeRamGB = 2.0
)

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
$PythonCommand = Get-Command python -ErrorAction SilentlyContinue
$OllamaCommand = Get-Command ollama -ErrorAction SilentlyContinue

if (-not $PythonCommand) { throw "Python nije pronadjen u PATH-u." }
if (-not $OllamaCommand) { throw "Ollama nije pronadjena u PATH-u." }

$OperatingSystem = Get-CimInstance Win32_OperatingSystem
$FreeRamGB = [math]::Round(($OperatingSystem.FreePhysicalMemory / 1MB), 2)
if ($FreeRamGB -lt $MinimumFreeRamGB) {
    throw "Nedovoljno slobodnog RAM-a: $FreeRamGB GB. Potrebno najmanje $MinimumFreeRamGB GB. Zatvori druge aplikacije i pokusaj kasnije."
}

$RunningModels = @(& $OllamaCommand.Source ps 2>$null)
if ($LASTEXITCODE -ne 0) { throw "Ne mogu provjeriti aktivne Ollama modele." }
if ($RunningModels.Count -gt 1) {
    throw "Ollama vec ima ucitan model. Benchmark se zaustavlja kako ne bi prekidao postojeci rad. Izlaz: $($RunningModels -join ' | ')"
}

$InstalledOutput = @(& $OllamaCommand.Source list)
if ($LASTEXITCODE -ne 0) { throw "Ne mogu procitati lokalni Ollama katalog." }
$InstalledModels = @(
    $InstalledOutput |
        Select-Object -Skip 1 |
        ForEach-Object { ($_ -split '\\s+')[0] } |
        Where-Object { $_ }
)

$PromptFile = Join-Path $ProjectRoot "benchmarks\croatian_eval_v2.json"
$Runner = Join-Path $ProjectRoot "benchmark_model.py"
$ReportDirectory = Join-Path $ProjectRoot "benchmark-results"
New-Item -ItemType Directory -Force -Path $ReportDirectory | Out-Null
$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$Completed = 0
$Skipped = 0

foreach ($Model in $Models) {
    if ($InstalledModels -notcontains $Model) {
        Write-Host "SKIP (nije instaliran, bez preuzimanja): $Model" -ForegroundColor Yellow
        $Skipped++
        continue
    }

    $SafeName = $Model -replace '[^A-Za-z0-9._-]', '_'
    $OutputFile = Join-Path $ReportDirectory "$Timestamp-$SafeName.json"
    Write-Host ""
    Write-Host "Benchmark: $Model" -ForegroundColor Cyan
    Write-Host "Slobodan RAM prije pokretanja: $FreeRamGB GB"

    try {
        $BenchmarkArgs = @(
            $Runner,
            "--provider", "ollama",
            "--base-url", $BaseUrl,
            "--model", $Model,
            "--prompts", $PromptFile,
            "--output", $OutputFile
        )
        & $PythonCommand.Source @BenchmarkArgs

        if ($LASTEXITCODE -ne 0) {
            throw "Benchmark nije uspio za model $Model (exit code $LASTEXITCODE)."
        }
        Write-Host "REPORT: $OutputFile" -ForegroundColor Green
        $Completed++
    }
    finally {
        # Unload only the model this script just benchmarked; never stop other models.
        & $OllamaCommand.Source stop $Model 2>$null | Out-Null
    }
}

Write-Host ""
Write-Host "Zavrseno. Uspjesno: $Completed; preskoceno jer nije instalirano: $Skipped."
Write-Host "Rezultati su spremljeni u: $ReportDirectory"
if ($Completed -eq 0) { throw "Nijedan trazeni model nije testiran." }
