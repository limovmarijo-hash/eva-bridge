[CmdletBinding()]
param(
    [switch]$SkipModelDownload
)

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
$ModelPath = Join-Path $env:LOCALAPPDATA "EVA\voice-models\faster-whisper-tiny"

Write-Host "EVA - opcionalna lokalna glasovna podrška" -ForegroundColor Cyan
Write-Host "Python paketi bit će instalirani u aktivno Python okruženje."
Write-Host "Whisper tiny model sprema se u: $ModelPath"
Write-Host "Nema plaćenih API poziva; preuzimanje modela zahtijeva internet."
$confirm = Read-Host "Nastaviti s instalacijom glasovnih paketa? (DA/ne)"
if ($confirm -cne "DA") {
    Write-Host "Instalacija otkazana. Ništa nije promijenjeno."
    exit 0
}

python -m pip install -r (Join-Path $ProjectRoot "requirements-voice.txt")
if ($LASTEXITCODE -ne 0) {
    throw "Instalacija glasovnih paketa nije uspjela."
}

if (-not $SkipModelDownload) {
    $downloadConfirm = Read-Host "Preuzeti besplatni Whisper tiny model (približno 75 MB)? (DA/ne)"
    if ($downloadConfirm -ceq "DA") {
        $env:EVA_WHISPER_MODEL_DEST = $ModelPath
        @'
import os
from huggingface_hub import snapshot_download
destination = os.environ["EVA_WHISPER_MODEL_DEST"]
snapshot_download(
    repo_id="Systran/faster-whisper-tiny",
    local_dir=destination,
)
print("VOICE_MODEL_READY:", destination)
'@ | python -
        if ($LASTEXITCODE -ne 0) {
            throw "Preuzimanje Whisper modela nije uspjelo."
        }
    }
}

Write-Host "Glasovna podrška je pripremljena. Pokreni Start-EVA-Chat.ps1." -ForegroundColor Green
