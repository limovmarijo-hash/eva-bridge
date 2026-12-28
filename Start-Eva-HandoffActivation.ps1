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

function Get-ConfirmedChatGPTThreadId {
  param(
    [System.Windows.Automation.AutomationElement]$Root,
    [IntPtr]$WindowHandle,
    [uint32]$ExpectedProcessId
  )
  if (-not [EvaHandoffWin32]::IsWindow($WindowHandle)) {
    throw 'CONFIRMED_THREAD_WINDOW_DISAPPEARED'
  }
  [uint32]$ActualProcessId = 0
  [void][EvaHandoffWin32]::GetWindowThreadProcessId($WindowHandle, [ref]$ActualProcessId)
  $WindowClass = New-Object System.Text.StringBuilder 256
  [void][EvaHandoffWin32]::GetClassName($WindowHandle, $WindowClass, $WindowClass.Capacity)
  if ($ActualProcessId -ne $ExpectedProcessId -or $WindowClass.ToString() -ne 'Chrome_WidgetWin_1') {
    throw 'CONFIRMED_THREAD_WINDOW_IDENTITY_CHANGED'
  }
  $ChromeProcess = Get-Process -Id $ActualProcessId -ErrorAction Stop
  if ($ChromeProcess.ProcessName -ne 'chrome') {
    throw 'CONFIRMED_THREAD_PROCESS_INVALID'
  }

  $OmniboxCondition = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::AutomationIdProperty,
    'omnibox'
  )
  $Omniboxes = $Root.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    $OmniboxCondition
  )
  if ($Omniboxes.Count -ne 1) {
    throw 'CONFIRMED_THREAD_OMNIBOX_NOT_UNIQUE'
  }
  $Omnibox = $Omniboxes.Item(0)
  $Properties = $Omnibox.Current
  if ($Properties.ProcessId -ne $ExpectedProcessId -or
      $Properties.ControlType -ne [System.Windows.Automation.ControlType]::Edit) {
    throw 'CONFIRMED_THREAD_OMNIBOX_INVALID'
  }
  $ValuePattern = $null
  if (-not $Omnibox.TryGetCurrentPattern(
    [System.Windows.Automation.ValuePattern]::Pattern,
    [ref]$ValuePattern
  )) {
    throw 'CONFIRMED_THREAD_URL_UNAVAILABLE'
  }
  $Address = [string]$ValuePattern.Current.Value
  $ParsedUri = $null
  if (-not [Uri]::TryCreate($Address, [UriKind]::Absolute, [ref]$ParsedUri) -or
      $ParsedUri.Scheme -ne 'https' -or
      $ParsedUri.Host -notin @('chatgpt.com', 'chat.openai.com')) {
    throw 'CONFIRMED_THREAD_URL_NOT_VERIFIED'
  }
  $Match = [regex]::Match($ParsedUri.AbsolutePath, '^/c/([A-Za-z0-9_-]{16,80})/?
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
$ThreadIdBeforeCapture = Get-ConfirmedChatGPTThreadId -Root $RootElement -WindowHandle $Stable.Handle -ExpectedProcessId ([uint32]$Stable.ProcessId)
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
$ThreadIdAfterCapture = Get-ConfirmedChatGPTThreadId -Root $RootElement -WindowHandle $Stable.Handle -ExpectedProcessId ([uint32]$Stable.ProcessId)
if ($ThreadIdBeforeCapture -ne $ThreadIdAfterCapture) {
  Write-Output 'EVA_GPT_HANDOFF_RESPONSE_PENDING'
  exit 0
}

$ResponseEnvelope = [ordered]@{
  schema_version = 1
  thread_id = $ThreadIdAfterCapture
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
)
  if (-not $Match.Success) {
    throw 'CONFIRMED_THREAD_ROUTE_NOT_VERIFIED'
  }
  return $Match.Groups[1].Value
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
$ThreadIdBeforeCapture = Get-ConfirmedChatGPTThreadId -Root $RootElement -WindowHandle $Stable.Handle -ExpectedProcessId ([uint32]$Stable.ProcessId)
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
$ThreadIdAfterCapture = Get-ConfirmedChatGPTThreadId -Root $RootElement -WindowHandle $Stable.Handle -ExpectedProcessId ([uint32]$Stable.ProcessId)
if ($ThreadIdBeforeCapture -ne $ThreadIdAfterCapture) {
  Write-Output 'EVA_GPT_HANDOFF_RESPONSE_PENDING'
  exit 0
}

$ResponseEnvelope = [ordered]@{
  schema_version = 1
  thread_id = $ThreadIdAfterCapture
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
)
  if (-not $Match.Success) {
    throw 'CONFIRMED_THREAD_ROUTE_NOT_VERIFIED'
  }
  return $Match.Groups[1].Value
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
