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
$PromptSentinel = "EVA_GPT_PROMPT_SENTINEL:$CorrelationId"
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

function Get-CorrelatedAssistantResponse {
  param([string]$PageText)
  # If UI Automation exposes the submitted prompt, skip its marker pair.
  # If it does not, the first visible begin marker belongs to the assistant.
  $PromptSentinelAt = $PageText.IndexOf($PromptSentinel, [StringComparison]::Ordinal)
  if ($PromptSentinelAt -ge 0) {
    $PromptBeginAt = $PageText.IndexOf(
      $BeginMarker, $PromptSentinelAt + $PromptSentinel.Length, [StringComparison]::Ordinal
    )
    if ($PromptBeginAt -lt 0) { return $null }
    $AssistantBeginAt = $PageText.IndexOf(
      $BeginMarker, $PromptBeginAt + $BeginMarker.Length, [StringComparison]::Ordinal
    )
  } else {
    $AssistantBeginAt = $PageText.IndexOf($BeginMarker, [StringComparison]::Ordinal)
  }
  if ($AssistantBeginAt -lt 0) { return $null }
  $AssistantEndAt = $PageText.IndexOf(
    $EndMarker, $AssistantBeginAt + $BeginMarker.Length, [StringComparison]::Ordinal
  )
  if ($AssistantEndAt -le $AssistantBeginAt) { return $null }
  $Text = $PageText.Substring(
    $AssistantBeginAt + $BeginMarker.Length,
    $AssistantEndAt - ($AssistantBeginAt + $BeginMarker.Length)
  ).Trim()
  if ([String]::IsNullOrWhiteSpace($Text)) { return $null }
  return $Text
}

while ([DateTime]::UtcNow -lt $Deadline) {
  Start-Sleep -Seconds 2
  $PageText = Get-ChatGPTDocumentText -Root $RootElement
  $CapturedResponse = Get-CorrelatedAssistantResponse -PageText $PageText
  if (-not [String]::IsNullOrWhiteSpace($CapturedResponse)) { break }
}

if ([String]::IsNullOrWhiteSpace($CapturedResponse)) {
  Write-Output 'EVA_GPT_HANDOFF_RESPONSE_PENDING'
  exit 0
}

Start-Sleep -Seconds 2
$PageText = Get-ChatGPTDocumentText -Root $RootElement
$CapturedResponse = Get-CorrelatedAssistantResponse -PageText $PageText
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
Write-Output 'EVA_GPT_HANDOFF_RESPONSE_RECEIVED'
