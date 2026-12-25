[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$PromptFile,
  [Parameter(Mandatory=$true)][string]$ResponseFile,
  [Parameter(Mandatory=$true)][string]$CorrelationId,
  [ValidateRange(30,900)][int]$WaitTimeoutSeconds = 600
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

Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public static class EvaHandoffWin32 {
  public class WindowInfo { public IntPtr Handle; public uint ProcessId; public string Title; }
  public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc callback, IntPtr param);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder text, int max);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr hWnd, StringBuilder className, int max);
  [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr hWnd);
  [DllImport("user32.dll", SetLastError=true)] public static extern bool PostMessage(IntPtr hWnd, uint message, IntPtr wParam, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr hWnd, int command);
  public static WindowInfo[] ChromeWindows(uint[] pids) {
    var allowed = new HashSet<uint>(pids); var found = new List<WindowInfo>();
    EnumWindows(delegate(IntPtr h, IntPtr p) {
      if (!IsWindowVisible(h)) return true;
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (!allowed.Contains(pid)) return true;
      var b = new StringBuilder(512); GetWindowText(h, b, b.Capacity);
      found.Add(new WindowInfo { Handle=h, ProcessId=pid, Title=b.ToString() }); return true;
    }, IntPtr.Zero);
    return found.ToArray();
  }
}
'@
function Get-ChromeWindows {
  $ids = @(Get-Process chrome -ErrorAction SilentlyContinue | ForEach-Object { [uint32]$_.Id })
  if ($ids.Count -eq 0) { return @() }
  return @([EvaHandoffWin32]::ChromeWindows($ids))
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
Start-Process -FilePath $Chrome -ArgumentList @('--new-window','https://chatgpt.com/')
$Target = $null
for ($i=0; $i -lt 60 -and -not $Target; $i++) {
  Start-Sleep -Seconds 1
  $Target = @(Get-ChromeWindows) | Where-Object {
    -not $Known.ContainsKey($_.Handle.ToInt64()) -and $_.Title -match 'ChatGPT'
  } | Select-Object -First 1
}
if (-not $Target) { throw 'A new ChatGPT window was not confirmed; no handoff was sent.' }
Start-Sleep -Seconds 5
$Stable = @(Get-ChromeWindows) | Where-Object {
  $_.Handle -eq $Target.Handle -and $_.Title -match 'ChatGPT'
} | Select-Object -First 1
if (-not $Stable) { throw 'ChatGPT window did not remain identifiable; no handoff was sent.' }
if ([EvaHandoffWin32]::IsIconic($Stable.Handle)) { [EvaHandoffWin32]::ShowWindowAsync($Stable.Handle,9) | Out-Null }
[void][EvaHandoffWin32]::SetForegroundWindow($Stable.Handle)
Start-Sleep -Seconds 2
if ([EvaHandoffWin32]::GetForegroundWindow() -ne $Stable.Handle) {
  throw 'The new ChatGPT window could not be focused; no handoff was sent.'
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
  if ($Candidate.Current.Name -match '(?i)message|ask anything|send a message|pitajte\s+chatgpt') {
    $Composer = $Candidate
    break
  }
}
if (-not $Composer) {
  throw 'ChatGPT composer was not found through Windows accessibility; no handoff was sent.'
}
$Composer.SetFocus()
Start-Sleep -Milliseconds 500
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

function Get-CorrelatedResponseText {
  param(
    [string]$PageText,
    [string]$BeginMarker,
    [string]$EndMarker
  )
  if ([String]::IsNullOrEmpty($PageText)) { return $null }

  # The submitted user prompt itself contains both markers. Never accept that
  # first pair as an assistant response: require a second complete pair after it.
  $PromptBeginAt = $PageText.IndexOf($BeginMarker, [StringComparison]::Ordinal)
  if ($PromptBeginAt -lt 0) { return $null }
  $PromptEndAt = $PageText.IndexOf($EndMarker, $PromptBeginAt + $BeginMarker.Length, [StringComparison]::Ordinal)
  if ($PromptEndAt -le $PromptBeginAt) { return $null }

  $ResponseBeginAt = $PageText.IndexOf($BeginMarker, $PromptEndAt + $EndMarker.Length, [StringComparison]::Ordinal)
  if ($ResponseBeginAt -lt 0) { return $null }
  $ResponseEndAt = $PageText.IndexOf($EndMarker, $ResponseBeginAt + $BeginMarker.Length, [StringComparison]::Ordinal)
  if ($ResponseEndAt -le $ResponseBeginAt) { return $null }

  $Response = $PageText.Substring(
    $ResponseBeginAt + $BeginMarker.Length,
    $ResponseEndAt - ($ResponseBeginAt + $BeginMarker.Length)
  ).Trim()
  if ([String]::IsNullOrWhiteSpace($Response) -or $Response.Length -gt 30000) {
    return $null
  }
  return $Response
}

while ([DateTime]::UtcNow -lt $Deadline) {
  Start-Sleep -Seconds 2
  $PageText = Get-ChatGPTDocumentText -Root $RootElement
  $CapturedResponse = Get-CorrelatedResponseText -PageText $PageText -BeginMarker $BeginMarker -EndMarker $EndMarker
  if (-not [String]::IsNullOrWhiteSpace($CapturedResponse)) { break }
}

if ([String]::IsNullOrWhiteSpace($CapturedResponse)) {
  Write-Output 'EVA_GPT_HANDOFF_RESPONSE_PENDING'
  exit 0
}

Start-Sleep -Seconds 2
$PageText = Get-ChatGPTDocumentText -Root $RootElement
$CapturedResponse = Get-CorrelatedResponseText -PageText $PageText -BeginMarker $BeginMarker -EndMarker $EndMarker
if ([String]::IsNullOrWhiteSpace($CapturedResponse)) {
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

# Managed-window cleanup is opt-in and must never invalidate a captured response.
try {
  if ($env:EVA_ENABLE_MANAGED_WINDOW_CLOSE -eq '1') {
  # Keep one completed EVA-managed ChatGPT window. Only close the exact window
  # previously recorded by this launcher; never enumerate or close user windows.
  $StateDirectory = Join-Path $env:LOCALAPPDATA 'EVA'
  $StatePath = Join-Path $StateDirectory 'GPT-Handoff-OwnedWindow.json'
  $PreviousWindow = $null
  if (Test-Path -LiteralPath $StatePath -PathType Leaf) {
    try {
      $PreviousWindow = Get-Content -LiteralPath $StatePath -Raw -Encoding UTF8 | ConvertFrom-Json
      $ParsedCorrelation = [Guid]::Empty
      $ValidCorrelation = [Guid]::TryParse([string]$PreviousWindow.correlation_id, [ref]$ParsedCorrelation)
      if ($PreviousWindow.schema_version -ne 1 -or
          [int64]$PreviousWindow.handle -le 0 -or
          [uint32]$PreviousWindow.process_id -le 0 -or
          -not $ValidCorrelation) {
        $PreviousWindow = $null
      }
    } catch {
      $PreviousWindow = $null
    }
  }
  New-Item -ItemType Directory -Force -Path $StateDirectory | Out-Null
  $WindowState = [ordered]@{
    schema_version = 1
    handle = $Stable.Handle.ToInt64()
    process_id = [uint32]$Stable.ProcessId
    correlation_id = $CorrelationId
    recorded_at = [DateTime]::UtcNow.ToString('o')
  }
  $TemporaryState = "$StatePath.tmp"
  [System.IO.File]::WriteAllText($TemporaryState, ($WindowState | ConvertTo-Json -Depth 3), (New-Object System.Text.UTF8Encoding($false)))
  Move-Item -LiteralPath $TemporaryState -Destination $StatePath -Force
  
  if ($PreviousWindow) {
    $OldHandle = [IntPtr]([int64]$PreviousWindow.handle)
    if ($OldHandle -ne $Stable.Handle -and
        [EvaHandoffWin32]::IsWindow($OldHandle) -and
        [EvaHandoffWin32]::IsWindowVisible($OldHandle)) {
      [uint32]$ActualProcessId = 0
      [void][EvaHandoffWin32]::GetWindowThreadProcessId($OldHandle, [ref]$ActualProcessId)
      $OldClass = New-Object System.Text.StringBuilder 256
      [void][EvaHandoffWin32]::GetClassName($OldHandle, $OldClass, $OldClass.Capacity)
      $OldTitle = New-Object System.Text.StringBuilder 512
      [void][EvaHandoffWin32]::GetWindowText($OldHandle, $OldTitle, $OldTitle.Capacity)
      $OldRoot = [System.Windows.Automation.AutomationElement]::FromHandle($OldHandle)
      $OldPageText = Get-ChatGPTDocumentText -Root $OldRoot
      $OldBeginMarker = "EVA_GPT_RESPONSE_BEGIN:$($PreviousWindow.correlation_id)"
      $OldEndMarker = "EVA_GPT_RESPONSE_END:$($PreviousWindow.correlation_id)"
      $HasCompletedPreviousResponse = (
        $OldPageText.Contains($OldBeginMarker) -and
        $OldPageText.Contains($OldEndMarker)
      )
      $IsExpectedOldWindow = (
        $ActualProcessId -eq [uint32]$PreviousWindow.process_id -and
        $OldClass.ToString() -eq 'Chrome_WidgetWin_1' -and
        $OldTitle.ToString() -match 'ChatGPT' -and
        $HasCompletedPreviousResponse
      )
      if ($IsExpectedOldWindow) {
        if ([EvaHandoffWin32]::PostMessage($OldHandle, [uint32]0x0010, [IntPtr]::Zero, [IntPtr]::Zero)) {
          Write-Output 'EVA_PREVIOUS_MANAGED_WINDOW_CLOSE_REQUESTED'
        } else {
          Write-Warning 'Previous EVA-managed ChatGPT window could not be closed gracefully.'
        }
      }
    }
  }
  }
} catch {
  Write-Warning 'Managed-window lifecycle failed after response capture; preserving successful handoff.'
}
Write-Output 'EVA_GPT_HANDOFF_RESPONSE_RECEIVED'
