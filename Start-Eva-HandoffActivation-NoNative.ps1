[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$PromptFile,
  [Parameter(Mandatory=$true)][string]$ResponseFile,
  [Parameter(Mandatory=$true)][string]$CorrelationId,
  [ValidateRange(30,900)][int]$WaitTimeoutSeconds = 600,
  [switch]$VerifyOnly
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $PromptFile)) { throw 'Handoff prompt file is missing.' }
if ($CorrelationId -notmatch '^[a-f0-9-]{36}$') { throw 'Invalid handoff correlation ID.' }
$Prompt = [System.IO.File]::ReadAllText((Resolve-Path -LiteralPath $PromptFile), [System.Text.Encoding]::UTF8).Trim()
if ([string]::IsNullOrWhiteSpace($Prompt) -or $Prompt.Length -gt 12000) {
  throw 'Handoff prompt is empty or exceeds 12000 characters.'
}
$Utf8 = New-Object System.Text.UTF8Encoding($false)
Set-Clipboard -Value $Prompt

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$DesktopElement = [System.Windows.Automation.AutomationElement]::RootElement
function Get-ChromeWindows {
  $ChromePids = @{}
  Get-Process chrome -ErrorAction SilentlyContinue | ForEach-Object { $ChromePids[[string]$_.Id] = $true }
  if ($ChromePids.Count -eq 0) { return @() }
  $DesktopWindows = $DesktopElement.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition
  )
  $Found = @()
  for ($i = 0; $i -lt $DesktopWindows.Count; $i++) {
    try {
      $Element = $DesktopWindows.Item($i)
      $Current = $Element.Current
      if ($Current.ClassName -eq 'Chrome_WidgetWin_1' -and $ChromePids.ContainsKey([string]$Current.ProcessId)) {
        $Found += [pscustomobject]@{
          Handle = [IntPtr]$Current.NativeWindowHandle
          ProcessId = [uint32]$Current.ProcessId
          Title = [string]$Current.Name
          Element = $Element
        }
      }
    } catch { }
  }
  return @($Found)
}
$Before = @(Get-ChromeWindows)
$Known = @{}
foreach ($w in $Before) { $Known[$w.Handle.ToInt64()] = $true }
$Chrome = @(
  (Get-Command chrome.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue),
  "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
  "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $Chrome) { throw 'Google Chrome was not found; no handoff was sent.' }
$EvaChromeProfile = Join-Path $env:LOCALAPPDATA 'EVA\ChromeAccessibilityTestProfile'
Start-Process -FilePath $Chrome -ArgumentList @(
  "--user-data-dir=$EvaChromeProfile",
  '--no-first-run',
  '--no-default-browser-check',
  '--force-renderer-accessibility',
  '--new-window',
  'https://chatgpt.com/'
) | Out-Null
$Target = $null
for ($i=0; $i -lt 60 -and -not $Target; $i++) {
  Start-Sleep -Seconds 1
  $EvaChromePids = @(
    Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" -ErrorAction SilentlyContinue |
      Where-Object { $_.CommandLine -like "*$EvaChromeProfile*" -and $_.CommandLine -notmatch '--type=' } |
      ForEach-Object { [uint32]$_.ProcessId }
  )
  $Target = @(Get-ChromeWindows) | Where-Object {
    -not $Known.ContainsKey($_.Handle.ToInt64()) -and $_.ProcessId -in $EvaChromePids
  } | Select-Object -First 1
}
if (-not $Target) { throw 'A new ChatGPT window was not confirmed; no handoff was sent.' }
Start-Sleep -Seconds 5
$Stable = @(Get-ChromeWindows) | Where-Object {
  $_.Handle -eq $Target.Handle -and $_.ProcessId -eq $Target.ProcessId
} | Select-Object -First 1
if (-not $Stable) { throw 'ChatGPT window did not remain identifiable; no handoff was sent.' }
$Shell = New-Object -ComObject WScript.Shell
if (-not $Shell.AppActivate([int]$Stable.ProcessId)) {
  throw 'The isolated EVA Chrome process could not be activated; no handoff was sent.'
}
Start-Sleep -Seconds 2
$FocusedWindow = @(Get-ChromeWindows) | Where-Object {
  $_.ProcessId -eq $Stable.ProcessId -and $_.Element.Current.HasKeyboardFocus
} | Select-Object -First 1
if (-not $FocusedWindow -or $FocusedWindow.Handle -ne $Stable.Handle) {
  throw 'The exact new EVA Chrome window did not receive keyboard focus; no handoff was sent.'
}

# Do not paste blindly into a browser window. Require an accessibility-visible
# ChatGPT composer and focus it explicitly before submitting the clipboard text.
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$RootElement = [System.Windows.Automation.AutomationElement]::FromHandle($Stable.Handle)
$EditCondition = [System.Windows.Automation.PropertyCondition]::new(
  [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
  [System.Windows.Automation.ControlType]::Edit
)
$Editors = $RootElement.FindAll([System.Windows.Automation.TreeScope]::Descendants, $EditCondition)
$Composer = $null
for ($i = 0; $i -lt $Editors.Count; $i++) {
  $Candidate = $Editors.Item($i)
  if ($Candidate.Current.Name -match '(?i)message|ask anything|send a message|pitajte\s+chatgpt|razgovor') {
    $Composer = $Candidate
    break
  }
}
if (-not $Composer) {
  throw 'ChatGPT composer was not found through Windows accessibility; no handoff was sent.'
}
$Composer.SetFocus()
Start-Sleep -Milliseconds 500
if ($VerifyOnly) {
  $FocusedComposer = [System.Windows.Automation.AutomationElement]::FocusedElement
  if ($FocusedComposer.Current.ProcessId -ne $Stable.ProcessId) {
    throw 'The ChatGPT composer did not receive keyboard focus; verification-only run stopped.'
  }
  Write-Output 'EVA_GPT_HANDOFF_READY'
  exit 0
}
$Shell = New-Object -ComObject WScript.Shell
$Shell.SendKeys('^v')
Start-Sleep -Milliseconds 900
$Shell.SendKeys('{ENTER}')
$SubmittedAt = [DateTime]::UtcNow.ToString('o')
Write-Output 'EVA_GPT_HANDOFF_SUBMITTED'

$BeginMarker = "EVA_GPT_RESPONSE_BEGIN:$CorrelationId"
$EndMarker = "EVA_GPT_RESPONSE_END:$CorrelationId"
$Deadline = [DateTime]::UtcNow.AddSeconds($WaitTimeoutSeconds)
$CapturedResponse = $null

function Get-ChatGPTDocumentText {
  param([System.Windows.Automation.AutomationElement]$Root)
  $Builder = New-Object System.Text.StringBuilder
  $DocumentCondition = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Document
  )
  $Documents = $Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $DocumentCondition)
  for ($j = 0; $j -lt $Documents.Count; $j++) {
    try {
      $Document = $Documents.Item($j)
      $TextPattern = $null
      if ($Document.TryGetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern, [ref]$TextPattern)) {
        [void]$Builder.AppendLine($TextPattern.DocumentRange.GetText(100000))
      }
    } catch { }
  }
  if ($Builder.Length -eq 0) {
    $TextCondition = New-Object System.Windows.Automation.PropertyCondition(
      [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
      [System.Windows.Automation.ControlType]::Text
    )
    $TextElements = $Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $TextCondition)
    for ($j = 0; $j -lt $TextElements.Count; $j++) {
      try { [void]$Builder.AppendLine($TextElements.Item($j).Current.Name) } catch { }
    }
  }
  return $Builder.ToString()
}

while ([DateTime]::UtcNow -lt $Deadline) {
  Start-Sleep -Seconds 2
  $PageText = Get-ChatGPTDocumentText -Root $RootElement
  $BeginAt = $PageText.LastIndexOf($BeginMarker, [StringComparison]::Ordinal)
  if ($BeginAt -ge 0) {
    $EndAt = $PageText.IndexOf($EndMarker, $BeginAt + $BeginMarker.Length, [StringComparison]::Ordinal)
    if ($EndAt -gt $BeginAt) {
      $CapturedResponse = $PageText.Substring($BeginAt + $BeginMarker.Length, $EndAt - ($BeginAt + $BeginMarker.Length)).Trim()
      if (-not [String]::IsNullOrWhiteSpace($CapturedResponse)) { break }
    }
  }
}

if ([String]::IsNullOrWhiteSpace($CapturedResponse)) {
  Write-Output 'EVA_GPT_HANDOFF_RESPONSE_PENDING'
  exit 0
}

Start-Sleep -Seconds 2
$PageText = Get-ChatGPTDocumentText -Root $RootElement
$BeginAt = $PageText.LastIndexOf($BeginMarker, [StringComparison]::Ordinal)
$EndAt = if ($BeginAt -ge 0) { $PageText.IndexOf($EndMarker, $BeginAt + $BeginMarker.Length, [StringComparison]::Ordinal) } else { -1 }
if ($BeginAt -lt 0 -or $EndAt -le $BeginAt) {
  Write-Output 'EVA_GPT_HANDOFF_RESPONSE_PENDING'
  exit 0
}
$CapturedResponse = $PageText.Substring($BeginAt + $BeginMarker.Length, $EndAt - ($BeginAt + $BeginMarker.Length)).Trim()
if ([String]::IsNullOrWhiteSpace($CapturedResponse) -or $CapturedResponse.Length -gt 30000) {
  Write-Output 'EVA_GPT_HANDOFF_RESPONSE_PENDING'
  exit 0
}

$ResponseEnvelope = [ordered]@{
  schema_version = 1
  correlation_id = $CorrelationId
  submitted_at = $SubmittedAt
  captured_at = [DateTime]::UtcNow.ToString('o')
  response_text = $CapturedResponse
}
$ResponseJson = $ResponseEnvelope | ConvertTo-Json -Depth 4
$ResponseDirectory = Split-Path -Parent $ResponseFile
if (-not (Test-Path -LiteralPath $ResponseDirectory)) {
  New-Item -ItemType Directory -Force -Path $ResponseDirectory | Out-Null
}
$TemporaryResponse = "$ResponseFile.tmp"
[System.IO.File]::WriteAllText($TemporaryResponse, $ResponseJson, (New-Object System.Text.UTF8Encoding($false)))
if (Test-Path -LiteralPath $ResponseFile) { Remove-Item -LiteralPath $ResponseFile -Force }
Move-Item -LiteralPath $TemporaryResponse -Destination $ResponseFile

# Previous-window closure is intentionally deferred until the UIA-only
# window identification and response-capture path has passed end-to-end tests.
# No existing Chrome window is closed by this staging launcher.
Write-Output 'EVA_GPT_HANDOFF_RESPONSE_RECEIVED'
