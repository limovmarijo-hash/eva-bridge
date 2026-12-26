param()
$ErrorActionPreference = 'Stop'
$path = Join-Path $PSScriptRoot 'Start-Eva-HandoffActivation-ExistingWindow.ps1'
$content = [IO.File]::ReadAllText($path)
$checks = [ordered]@{
  'does_not_open_new_windows' = ($content -notmatch '(?i)--new-window|Start-Process')
  'does_not_use_native_pinvoke' = ($content -notmatch 'DllImport|Add-Type\s+-TypeDefinition')
  'requires_existing_chatgpt_composer' = ($content -match 'NO_EXISTING_CHATGPT_COMPOSER')
  'rejects_ambiguous_windows' = ($content -match 'AMBIGUOUS_CHATGPT_WINDOWS')
  'verifies_focus_before_send' = ($content -match 'COMPOSER_FOCUS_NOT_CONFIRMED')
  'requires_focused_edit_composer' = (($content -match '\$Focused\.Current\.ControlType') -and ($content -match '\$Focused\.Current\.Name'))
  'prevents_overlapping_runs' = ($content -match 'EVA_HANDOFF_ALREADY_RUNNING')
  'supports_verify_only' = ($content -match '\[switch\]\$VerifyOnly')
  'does_not_close_windows' = ($content -notmatch 'PostMessage|CloseMainWindow|Stop-Process')
}
foreach ($key in $checks.Keys) {
  Write-Output ("{0}={1}" -f $key, [bool]$checks[$key])
}
if (@($checks.Values | Where-Object { -not $_ }).Count -gt 0) { exit 1 }
Write-Output 'ALL_STATIC_REGRESSION_CHECKS_PASSED'
exit 0
