[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$PromptFile,
  [Parameter(Mandatory=$true)][string]$ResponseFile,
  [Parameter(Mandatory=$true)][string]$CorrelationId,
  [ValidateRange(30,900)][int]$WaitTimeoutSeconds = 600,
  [switch]$VerifyOnly
)
$ErrorActionPreference = 'Stop'
$mutex = New-Object System.Threading.Mutex($false, 'Local\EVA_ChatGPT_Handoff_ExistingWindow')
$hasMutex = $false
try {
  $hasMutex = $mutex.WaitOne(0)
  if (-not $hasMutex) { throw 'EVA_HANDOFF_ALREADY_RUNNING; refusing overlapping activation.' }
  if (-not (Test-Path -LiteralPath $PromptFile -PathType Leaf)) { throw 'Handoff prompt file is missing.' }
  if ($CorrelationId -notmatch '^[a-f0-9-]{36}$') { throw 'Invalid handoff correlation ID.' }
  $Prompt = [System.IO.File]::ReadAllText((Resolve-Path -LiteralPath $PromptFile), [System.Text.Encoding]::UTF8).Trim()
  if ([string]::IsNullOrWhiteSpace($Prompt) -or $Prompt.Length -gt 12000) {
    throw 'Handoff prompt is empty or exceeds 12000 characters.'
  }

  Add-Type -AssemblyName UIAutomationClient
  Add-Type -AssemblyName UIAutomationTypes
  $Desktop = [System.Windows.Automation.AutomationElement]::RootElement
  $TopWindows = $Desktop.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition
  )
  $Candidates = @()
  for ($i=0; $i -lt $TopWindows.Count; $i++) {
    try {
      $w = $TopWindows.Item($i)
      $p = $w.Current
      if ($p.ClassName -ne 'Chrome_WidgetWin_1') { continue }
      if ($p.Name -notmatch '(?i)ChatGPT') { continue }
      if ($p.Name -match '(?i)Accessibility Internals|Omnibox Popup|Chrome Native UI') { continue }
      $editCondition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::Edit
      )
      $edits = $w.FindAll([System.Windows.Automation.TreeScope]::Descendants, $editCondition)
      $composer = $null
      for ($j=0; $j -lt $edits.Count; $j++) {
        $e = $edits.Item($j)
        if ($e.Current.Name -match '(?i)message|ask anything|send a message|pitajte\s+chatgpt|razgovor') {
          $composer = $e
          break
        }
      }
      if ($composer) {
        $Candidates += [pscustomobject]@{
          Window = $w
          Handle = [IntPtr]$p.NativeWindowHandle
          ProcessId = [uint32]$p.ProcessId
          Title = [string]$p.Name
          Composer = $composer
        }
      }
    } catch { }
  }
  if ($Candidates.Count -eq 0) {
    throw 'NO_EXISTING_CHATGPT_COMPOSER; no window was opened and no message was sent.'
  }
  if ($Candidates.Count -ne 1) {
    $titles = ($Candidates | ForEach-Object { $_.Title }) -join ' | '
    throw "AMBIGUOUS_CHATGPT_WINDOWS; found $($Candidates.Count) eligible windows: $titles. No message was sent."
  }
  $Target = $Candidates[0]
  $Target.Window.SetFocus()
  Start-Sleep -Milliseconds 400
  $Target.Composer.SetFocus()
  Start-Sleep -Milliseconds 400
  $Focused = [System.Windows.Automation.AutomationElement]::FocusedElement
  if ($Focused.Current.ProcessId -ne $Target.ProcessId -or
      $Focused.Current.ControlType -ne [System.Windows.Automation.ControlType]::Edit -or
      $Focused.Current.Name -notmatch '(?i)message|ask anything|send a message|pitajte\\s+chatgpt|razgovor') {
    throw 'COMPOSER_FOCUS_NOT_CONFIRMED; focused control is not the expected ChatGPT composer; no message was sent.'
  }
  if ($VerifyOnly) {
    Write-Output 'EVA_EXISTING_CHATGPT_WINDOW_READY'
    Write-Output ("TARGET_TITLE=" + $Target.Title)
    Write-Output ("TARGET_PID=" + $Target.ProcessId)
    exit 0
  }

  Set-Clipboard -Value $Prompt
  $shell = New-Object -ComObject WScript.Shell
  $shell.SendKeys('^v')
  Start-Sleep -Milliseconds 900
  $shell.SendKeys('{ENTER}')
  $SubmittedAt = [DateTime]::UtcNow.ToString('o')
  Write-Output 'EVA_GPT_HANDOFF_SUBMITTED'
  Write-Output ("TARGET_TITLE=" + $Target.Title)

  function Get-ChatGPTDocumentText {
    param([System.Windows.Automation.AutomationElement]$Root)
    $builder = New-Object System.Text.StringBuilder
    $docCondition = New-Object System.Windows.Automation.PropertyCondition(
      [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
      [System.Windows.Automation.ControlType]::Document
    )
    $docs = $Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $docCondition)
    for ($k=0; $k -lt $docs.Count; $k++) {
      try {
        $pattern = $null
        if ($docs.Item($k).TryGetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern, [ref]$pattern)) {
          [void]$builder.AppendLine($pattern.DocumentRange.GetText(100000))
        }
      } catch { }
    }
    if ($builder.Length -eq 0) {
      $textCondition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::Text
      )
      $texts = $Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $textCondition)
      for ($k=0; $k -lt $texts.Count; $k++) {
        try { [void]$builder.AppendLine($texts.Item($k).Current.Name) } catch { }
      }
    }
    return $builder.ToString()
  }

  $beginMarker = "EVA_GPT_RESPONSE_BEGIN:$CorrelationId"
  $endMarker = "EVA_GPT_RESPONSE_END:$CorrelationId"
  $deadline = [DateTime]::UtcNow.AddSeconds($WaitTimeoutSeconds)
  $captured = $null
  while ([DateTime]::UtcNow -lt $deadline) {
    Start-Sleep -Seconds 2
    $page = Get-ChatGPTDocumentText -Root $Target.Window
    $start = $page.LastIndexOf($beginMarker, [StringComparison]::Ordinal)
    if ($start -ge 0) {
      $finish = $page.IndexOf($endMarker, $start + $beginMarker.Length, [StringComparison]::Ordinal)
      if ($finish -gt $start) {
        $captured = $page.Substring($start + $beginMarker.Length, $finish - ($start + $beginMarker.Length)).Trim()
        if (-not [string]::IsNullOrWhiteSpace($captured)) { break }
      }
    }
  }
  if ([string]::IsNullOrWhiteSpace($captured)) {
    Write-Output 'EVA_GPT_HANDOFF_RESPONSE_PENDING'
    exit 0
  }
  if ($captured.Length -gt 30000) { throw 'Captured response exceeded the 30000-character safety limit.' }

  $envelope = [ordered]@{
    schema_version = 1
    correlation_id = $CorrelationId
    submitted_at = $SubmittedAt
    captured_at = [DateTime]::UtcNow.ToString('o')
    response_text = $captured
  }
  $directory = Split-Path -Parent $ResponseFile
  if (-not (Test-Path -LiteralPath $directory)) { New-Item -ItemType Directory -Force -Path $directory | Out-Null }
  $tmp = "$ResponseFile.tmp"
  [System.IO.File]::WriteAllText($tmp, ($envelope | ConvertTo-Json -Depth 4), (New-Object System.Text.UTF8Encoding($false)))
  Move-Item -LiteralPath $tmp -Destination $ResponseFile -Force
  Write-Output 'EVA_GPT_HANDOFF_RESPONSE_RECEIVED'
}
finally {
  if ($hasMutex) { [void]$mutex.ReleaseMutex() }
  $mutex.Dispose()
}
