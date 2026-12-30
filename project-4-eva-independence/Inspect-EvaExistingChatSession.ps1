#requires -Version 5.1
<#
Read-only inventory of the current foreground window and its UI Automation
structure. Does not focus controls, type, send, navigate, open, or close windows.
Conversation URL is never printed; only a structurally recognized /c/<id>
identifier is returned for local inspection.
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

if (-not ("EvaExistingChatSessionProbeNative" -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class EvaExistingChatSessionProbeNative {
    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll", SetLastError = true)]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);
}
"@
}

$hwnd = [EvaExistingChatSessionProbeNative]::GetForegroundWindow()
if ($hwnd -eq [IntPtr]::Zero) {
    throw "No foreground window is available."
}

[uint32]$ownerPid = 0
[void][EvaExistingChatSessionProbeNative]::GetWindowThreadProcessId($hwnd, [ref]$ownerPid)
if ($ownerPid -eq 0) {
    throw "The foreground window owner could not be identified."
}

$process = Get-Process -Id $ownerPid -ErrorAction Stop
$processPath = $null
try { $processPath = $process.MainModule.FileName } catch { $processPath = $null }

$root = [System.Windows.Automation.AutomationElement]::FromHandle($hwnd)
if ($null -eq $root) {
    throw "UI Automation could not bind to the foreground window."
}

$omniboxes = @()
$editControls = @()
$documents = @()
$conversationHost = $null
$routeClass = "not_chrome"
$threadId = $null

if ($process.ProcessName -ieq "chrome") {
    $omniboxCondition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::AutomationIdProperty,
        "omnibox"
    )
    $omniboxes = $root.FindAll(
        [System.Windows.Automation.TreeScope]::Descendants,
        $omniboxCondition
    )

    if ($omniboxes.Count -eq 1) {
        try {
            $valuePattern = [System.Windows.Automation.ValuePattern]$omniboxes[0].GetCurrentPattern(
                [System.Windows.Automation.ValuePattern]::Pattern
            )
            $activeUri = [Uri]$valuePattern.Current.Value
            if ($activeUri.IsAbsoluteUri -and $activeUri.Scheme -eq "https") {
                $conversationHost = $activeUri.Host.ToLowerInvariant()
                if ($conversationHost -in @("chatgpt.com", "chat.openai.com")) {
                    if ($activeUri.AbsolutePath -match "^/c/([A-Za-z0-9-]{8,128})/?$") {
                        $threadId = $Matches[1]
                        $routeClass = "existing_conversation_candidate"
                    } elseif ($activeUri.AbsolutePath -in @("/", "/")) {
                        $routeClass = "chatgpt_home_or_new_chat"
                    } else {
                        $routeClass = "other_chatgpt_route"
                    }
                } else {
                    $routeClass = "non_chatgpt_https"
                }
            } else {
                $routeClass = "non_https_or_relative"
            }
        } catch {
            $routeClass = "omnibox_value_unavailable"
        }
    } elseif ($omniboxes.Count -eq 0) {
        $routeClass = "omnibox_not_exposed"
    } else {
        $routeClass = "ambiguous_omnibox"
    }

    $editCondition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::Edit
    )
    $allEdits = $root.FindAll(
        [System.Windows.Automation.TreeScope]::Descendants,
        $editCondition
    )
    $editLimit = [Math]::Min($allEdits.Count, 40)
    for ($i = 0; $i -lt $editLimit; $i++) {
        $element = $allEdits[$i]
        $automationId = [string]$element.Current.AutomationId
        if ($automationId -eq "omnibox") { continue }
        $editControls += [pscustomobject]@{
            automation_id = $automationId
            class_name = [string]$element.Current.ClassName
            framework_id = [string]$element.Current.FrameworkId
            keyboard_focusable = [bool]$element.Current.IsKeyboardFocusable
            offscreen = [bool]$element.Current.IsOffscreen
        }
    }

    $documentCondition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::Document
    )
    $allDocuments = $root.FindAll(
        [System.Windows.Automation.TreeScope]::Descendants,
        $documentCondition
    )
    $documentLimit = [Math]::Min($allDocuments.Count, 20)
    for ($i = 0; $i -lt $documentLimit; $i++) {
        $element = $allDocuments[$i]
        $documents += [pscustomobject]@{
            automation_id = [string]$element.Current.AutomationId
            class_name = [string]$element.Current.ClassName
            framework_id = [string]$element.Current.FrameworkId
            offscreen = [bool]$element.Current.IsOffscreen
        }
    }
}

[pscustomobject]@{
    schema_version = 1
    observed_at_utc = [DateTime]::UtcNow.ToString("o")
    foreground_hwnd = ("0x{0:X}" -f $hwnd.ToInt64())
    process_id = $ownerPid
    process_name = $process.ProcessName
    process_path = $processPath
    foreground_is_chrome = ($process.ProcessName -ieq "chrome")
    omnibox_count = $omniboxes.Count
    conversation_host = $conversationHost
    route_classification = $routeClass
    thread_id_candidate = $threadId
    document_count = $documents.Count
    documents = @($documents)
    edit_control_count = $editControls.Count
    edit_controls = @($editControls)
    read_only = $true
    focused_control_changed = $false
    message_sent = $false
    raw_url_emitted = $false
} | ConvertTo-Json -Depth 6
