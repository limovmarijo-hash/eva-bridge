#requires -Version 5.1
<#
Read-only inventory of the current foreground window and its UI Automation
structure. Does not focus controls, type, send, navigate, open, or close windows.
Conversation URL is never printed; only a structurally recognized /c/<id>
identifier is returned for local inspection.
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "Eva-ChatRouteClassifier.ps1")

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
$processStartTimeUtc = $null
try {
    $processStartTimeUtc = $process.StartTime.ToUniversalTime().ToString("o")
} catch {
    # Missing process provenance prevents a stable foreground identity claim.
}
$root = [System.Windows.Automation.AutomationElement]::FromHandle($hwnd)
if ($null -eq $root) {
    throw "UI Automation could not bind to the foreground window."
}

function Get-EvaExistingChatRuntimeId {
    param(
        [Parameter(Mandatory = $true)]
        [System.Windows.Automation.AutomationElement]$Element
    )

    # RuntimeId is optional provider metadata, never identity proof.
    try {
        return @($Element.GetRuntimeId() | ForEach-Object { [int]$_ })
    } catch {
        return @()
    }
}

function Get-EvaExistingChatControlAncestry {
    param(
        [Parameter(Mandatory = $true)]
        [System.Windows.Automation.AutomationElement]$Element,
        [Parameter(Mandatory = $true)]
        [System.Windows.Automation.TreeWalker]$Walker,
        [ValidateRange(1, 8)]
        [int]$MaximumDepth = 6
    )

    $path = @()
    $complete = $true
    $parent = $null
    try {
        $parent = $Walker.GetParent($Element)
    } catch {
        $complete = $false
    }

    $depth = 0
    while ($complete -and $null -ne $parent -and $depth -lt $MaximumDepth) {
        try {
            $currentParent = $parent.Current
            $parentRuntimeId = @(Get-EvaExistingChatRuntimeId -Element $parent)
            $path += [pscustomobject]@{
                control_type = [string]$currentParent.ControlType.ProgrammaticName
                process_id = [int]$currentParent.ProcessId
                automation_id = [string]$currentParent.AutomationId
                class_name = [string]$currentParent.ClassName
                framework_id = [string]$currentParent.FrameworkId
                native_window_handle = [int]$currentParent.NativeWindowHandle
                runtime_id = @($parentRuntimeId)
            }
            $parent = $Walker.GetParent($parent)
        } catch {
            $complete = $false
        }
        $depth++
    }
    if ($null -ne $parent -and $depth -ge $MaximumDepth) {
        $complete = $false
    }

    return [pscustomobject]@{
        path = @($path)
        complete = [bool]$complete
    }
}

$omniboxes = @()
$omniboxOwnerMismatch = $false
$omniboxControlTypeMismatch = $false
$editControls = @()
$editControlsDiscovered = 0
$documents = @()
$documentsDiscovered = 0
$documentInventoryTruncated = $false
$conversationHost = $null
$routeClass = "not_chrome"
$threadId = $null
$enumerationNodeLimit = 2000
$enumerationNodesDiscovered = 0
$enumerationNodesVisited = 0
$enumerationTruncated = $false

if ($process.ProcessName -ieq "chrome") {
    $walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
    $pending = New-Object System.Collections.Stack
    $pending.Push($root)
    $enumerationNodesDiscovered = 1
    while ($pending.Count -gt 0 -and $enumerationNodesVisited -lt $enumerationNodeLimit) {
        $element = $pending.Pop()
        $enumerationNodesVisited++

        try {
            $current = $element.Current
            $controlType = $current.ControlType
            $automationId = [string]$current.AutomationId

            if ($automationId -eq "omnibox") {
                # The Chrome address bar is an Edit control. An element with the
                # same automation ID but a different control type is not a route source.
                if ($controlType -ne [System.Windows.Automation.ControlType]::Edit) {
                    $omniboxControlTypeMismatch = $true
                } elseif ([int]$current.ProcessId -eq [int]$ownerPid) {
                    # UIA trees can expose provider-owned elements from another process.
                    # Never read a route candidate unless the element belongs to the
                    # foreground process whose identity was captured above.
                    $omniboxes += $element
                } else {
                    $omniboxOwnerMismatch = $true
                }
            }

            if ($controlType -eq [System.Windows.Automation.ControlType]::Edit -and
                $automationId -ne "omnibox") {
                # Count every observed Edit independently from the retained-list cap.
                $editControlsDiscovered++
                if ($editControls.Count -lt 40) {
                    $runtimeId = @()
                try {
                    $runtimeId = @($element.GetRuntimeId() | ForEach-Object { [int]$_ })
                } catch {
                    $runtimeId = @()
                }
                $ancestry = Get-EvaExistingChatControlAncestry -Element $element -Walker $walker -MaximumDepth 6
                # Bind this Edit structurally to its nearest Document ancestor.
                # RuntimeIds are transient UIA metadata, not durable thread identity.
                $documentAncestor = $ancestry.path |
                    Where-Object { $_.control_type -eq "ControlType.Document" } |
                    Select-Object -First 1
                $documentAncestorRuntimeId = @()
                if ($null -ne $documentAncestor) {
                    $documentAncestorRuntimeId = @($documentAncestor.runtime_id)
                }
                $documentAncestorBound = (
                    $ancestry.complete -and
                    $null -ne $documentAncestor -and
                    $documentAncestorRuntimeId.Count -gt 0
                )
                $editControls += [pscustomobject]@{
                    control_type = "Edit"
                    process_id = [int]$current.ProcessId
                    parent_path = @($ancestry.path)
                    parent_path_complete = [bool]$ancestry.complete
                    document_ancestor_runtime_id = @($documentAncestorRuntimeId)
                    document_ancestor_bound = [bool]$documentAncestorBound
                    automation_id = $automationId
                    class_name = [string]$current.ClassName
                    framework_id = [string]$current.FrameworkId
                    native_window_handle = [int]$current.NativeWindowHandle
                    runtime_id = @($runtimeId)
                    enabled = [bool]$current.IsEnabled
                    has_keyboard_focus = [bool]$current.HasKeyboardFocus
                    keyboard_focusable = [bool]$current.IsKeyboardFocusable
                    offscreen = [bool]$current.IsOffscreen
                    }
                }
            } elseif ($controlType -eq [System.Windows.Automation.ControlType]::Document) {
                # Count every observed Document independently of the bounded retained list.
                $documentsDiscovered++
                if ($documents.Count -lt 20) {
                    $runtimeId = @()
                    try {
                        $runtimeId = @($element.GetRuntimeId() | ForEach-Object { [int]$_ })
                    } catch {
                        $runtimeId = @()
                    }
                    $ancestry = Get-EvaExistingChatControlAncestry -Element $element -Walker $walker -MaximumDepth 6
                    $documents += [pscustomobject]@{
                        control_type = "Document"
                        process_id = [int]$current.ProcessId
                        parent_path = @($ancestry.path)
                        parent_path_complete = [bool]$ancestry.complete
                        automation_id = $automationId
                        class_name = [string]$current.ClassName
                        framework_id = [string]$current.FrameworkId
                        native_window_handle = [int]$current.NativeWindowHandle
                        runtime_id = @($runtimeId)
                        enabled = [bool]$current.IsEnabled
                        has_keyboard_focus = [bool]$current.HasKeyboardFocus
                        offscreen = [bool]$current.IsOffscreen
                    }
                }
            }
        } catch {
            $enumerationTruncated = $true
        }

        try {
            $child = $walker.GetFirstChild($element)
        } catch {
            $enumerationTruncated = $true
            $child = $null
        }
        while ($null -ne $child) {
            # Count discovered nodes across both visited and pending work.
            # This enforces one global budget rather than two independent caps.
            if ($enumerationNodesDiscovered -ge $enumerationNodeLimit) {
                $enumerationTruncated = $true
                break
            }
            $pending.Push($child)
            $enumerationNodesDiscovered++
            try {
                $child = $walker.GetNextSibling($child)
            } catch {
                # An incomplete sibling chain is not a complete inventory.
                # Fail closed so no conversation candidate can be emitted.
                $enumerationTruncated = $true
                $child = $null
            }
        }
        if ($enumerationTruncated) { break }
    }

    if ($pending.Count -gt 0) {
        $enumerationTruncated = $true
    }

    # The inventory is intentionally capped. Reaching the cap makes uniqueness
    # unknowable, so an observed match cannot be promoted to a complete binding.
    # Either the Document cap or any incomplete global UIA traversal makes uniqueness unknowable.
    $documentInventoryTruncated = ($enumerationTruncated -or $documentsDiscovered -gt $documents.Count)
    foreach ($edit in $editControls) {
        $documentMatches = @()
        $ancestorRuntimeId = @($edit.document_ancestor_runtime_id)
        if ($edit.parent_path_complete -and $ancestorRuntimeId.Count -gt 0) {
            $ancestorRuntimeKey = $ancestorRuntimeId -join ","
            $documentMatches = @($documents | Where-Object {
                $_.process_id -eq [int]$edit.process_id -and
                (@($_.runtime_id) -join ",") -ceq $ancestorRuntimeKey
            })
        }
        $edit | Add-Member -NotePropertyName document_inventory_match_count -NotePropertyValue $documentMatches.Count -Force
        $edit | Add-Member -NotePropertyName document_inventory_bound -NotePropertyValue ([bool](
            -not $documentInventoryTruncated -and
            $edit.document_ancestor_bound -and
            $documentMatches.Count -eq 1
        )) -Force
    }

    if ($enumerationTruncated) {
        $routeClass = "uia_enumeration_truncated"
    } elseif ($omniboxControlTypeMismatch) {
        $routeClass = "omnibox_control_type_mismatch"
    } elseif ($omniboxOwnerMismatch) {
        # A foreign-process omnibox makes the inventory ambiguous; fail closed.
        $routeClass = "omnibox_owner_mismatch"
    } elseif ($omniboxes.Count -eq 1) {
        # The foreground may change after UIA enumeration. Revalidate its
        # process instance before reading even the diagnostic omnibox value.
        $preReadForegroundStable = $false
        try {
            $preReadHwnd = [EvaExistingChatSessionProbeNative]::GetForegroundWindow()
            if ($preReadHwnd -eq $hwnd -and $null -ne $processStartTimeUtc) {
                [uint32]$preReadOwnerPid = 0
                [void][EvaExistingChatSessionProbeNative]::GetWindowThreadProcessId(
                    $preReadHwnd, [ref]$preReadOwnerPid
                )
                if ($preReadOwnerPid -eq $ownerPid) {
                    $preReadProcess = Get-Process -Id $preReadOwnerPid -ErrorAction Stop
                    $preReadStartTimeUtc = $preReadProcess.StartTime.ToUniversalTime().ToString("o")
                    $preReadForegroundStable = (
                        $preReadProcess.ProcessName -ieq $process.ProcessName -and
                        $preReadStartTimeUtc -ceq $processStartTimeUtc
                    )
                }
            }
        } catch {
            $preReadForegroundStable = $false
        }

        if (-not $preReadForegroundStable) {
            $routeClass = "foreground_window_changed_before_route_read"
        } else {
            # Recheck the retained UIA element itself immediately before obtaining
            # ValuePattern. A provider can invalidate or re-parent an element after
            # the inventory pass; never read it unless its owner and identity persist.
            $preReadOmniboxOwnerStable = $false
            try {
                $preReadOmniboxCurrent = $omniboxes[0].Current
                $preReadOmniboxOwnerStable = (
                    [int]$preReadOmniboxCurrent.ProcessId -eq [int]$ownerPid -and
                    [string]$preReadOmniboxCurrent.AutomationId -ceq "omnibox" -and
                    $preReadOmniboxCurrent.ControlType -eq [System.Windows.Automation.ControlType]::Edit
                )
            } catch {
                $preReadOmniboxOwnerStable = $false
            }

            if (-not $preReadOmniboxOwnerStable) {
                $routeClass = "omnibox_owner_changed_before_route_read"
            } else {
                # UIA property access above can itself take time. Revalidate the
                # foreground process instance again immediately before acquiring
                # ValuePattern, after the retained element owner check.
                $prePatternForegroundStable = $false
                try {
                    $prePatternHwnd = [EvaExistingChatSessionProbeNative]::GetForegroundWindow()
                    if ($prePatternHwnd -eq $hwnd -and $null -ne $processStartTimeUtc) {
                        [uint32]$prePatternOwnerPid = 0
                        [void][EvaExistingChatSessionProbeNative]::GetWindowThreadProcessId(
                            $prePatternHwnd, [ref]$prePatternOwnerPid
                        )
                        if ($prePatternOwnerPid -eq $ownerPid) {
                            $prePatternProcess = Get-Process -Id $prePatternOwnerPid -ErrorAction Stop
                            $prePatternStartTimeUtc = $prePatternProcess.StartTime.ToUniversalTime().ToString("o")
                            $prePatternForegroundStable = (
                                $prePatternProcess.ProcessName -ieq $process.ProcessName -and
                                $prePatternStartTimeUtc -ceq $processStartTimeUtc
                            )
                        }
                    }
                } catch {
                    $prePatternForegroundStable = $false
                }

                if (-not $prePatternForegroundStable) {
                    $routeClass = "foreground_window_changed_before_value_pattern"
                } else {
                    try {
                        $valuePattern = [System.Windows.Automation.ValuePattern]$omniboxes[0].GetCurrentPattern(
                            [System.Windows.Automation.ValuePattern]::Pattern
                        )

                        # Pattern acquisition can itself cross a UIA provider delay.
                        # Recheck both the retained element owner and foreground
                        # process instance immediately before reading its value.
                        $postPatternOmniboxOwnerStable = $false
                        try {
                            $postPatternOmniboxCurrent = $omniboxes[0].Current
                            $postPatternOmniboxOwnerStable = (
                                [int]$postPatternOmniboxCurrent.ProcessId -eq [int]$ownerPid -and
                                [string]$postPatternOmniboxCurrent.AutomationId -ceq "omnibox" -and
                                $postPatternOmniboxCurrent.ControlType -eq [System.Windows.Automation.ControlType]::Edit
                            )
                        } catch {
                            $postPatternOmniboxOwnerStable = $false
                        }

                        $postPatternForegroundStable = $false
                        try {
                            $postPatternHwnd = [EvaExistingChatSessionProbeNative]::GetForegroundWindow()
                            if ($postPatternHwnd -eq $hwnd -and $null -ne $processStartTimeUtc) {
                                [uint32]$postPatternOwnerPid = 0
                                [void][EvaExistingChatSessionProbeNative]::GetWindowThreadProcessId(
                                    $postPatternHwnd, [ref]$postPatternOwnerPid
                                )
                                if ($postPatternOwnerPid -eq $ownerPid) {
                                    $postPatternProcess = Get-Process -Id $postPatternOwnerPid -ErrorAction Stop
                                    $postPatternStartTimeUtc = $postPatternProcess.StartTime.ToUniversalTime().ToString("o")
                                    $postPatternForegroundStable = (
                                        $postPatternProcess.ProcessName -ieq $process.ProcessName -and
                                        $postPatternStartTimeUtc -ceq $processStartTimeUtc
                                    )
                                }
                            }
                        } catch {
                            $postPatternForegroundStable = $false
                        }

                        if (-not $postPatternOmniboxOwnerStable) {
                            $routeClass = "omnibox_owner_changed_before_value_read"
                        } elseif (-not $postPatternForegroundStable) {
                            $routeClass = "foreground_window_changed_before_value_read"
                        } else {
                            $activeUri = [Uri]$valuePattern.Current.Value
                            $route = Get-EvaChatRouteClassification -Uri $activeUri
                            $conversationHost = $route.ConversationHost
                            $routeClass = $route.RouteClass
                            $threadId = $route.ThreadIdCandidate
                        }
                    } catch {
                        # A failed URI read/classification must never leave a partial candidate.
                        $routeClass = "omnibox_value_unavailable"
                        $conversationHost = $null
                        $threadId = $null
                    }
                }
            }
        }
    } elseif ($omniboxes.Count -eq 0) {
        $routeClass = "omnibox_not_exposed"
    } else {
        $routeClass = "ambiguous_omnibox"
    }
}


# Revalidate the foreground HWND and owning process after UIA enumeration.
# The foreground window may change while a slow provider is being inspected.
$foregroundIdentityStable = $false
try {
    $finalHwnd = [EvaExistingChatSessionProbeNative]::GetForegroundWindow()
    if ($finalHwnd -eq $hwnd -and $null -ne $processStartTimeUtc) {
        [uint32]$finalOwnerPid = 0
        [void][EvaExistingChatSessionProbeNative]::GetWindowThreadProcessId(
            $finalHwnd, [ref]$finalOwnerPid
        )
        if ($finalOwnerPid -eq $ownerPid) {
            $finalProcess = Get-Process -Id $finalOwnerPid -ErrorAction Stop
            $finalStartTimeUtc = $finalProcess.StartTime.ToUniversalTime().ToString("o")
            $foregroundIdentityStable = (
                $finalProcess.ProcessName -ieq $process.ProcessName -and
                $finalStartTimeUtc -ceq $processStartTimeUtc
            )
        }
    }
} catch {
    $foregroundIdentityStable = $false
}

if (-not $foregroundIdentityStable) {
    # Never associate a route candidate with a window that changed during inspection.
    $routeClass = "foreground_window_changed_during_probe"
    $conversationHost = $null
    $threadId = $null
}

# Enforce one serialization invariant even if an earlier branch regresses:
# only a canonical ChatGPT route with a syntactically valid candidate may
# retain a thread ID. URL-derived candidates remain untrusted metadata.
$conversationCandidateValid = (
    $routeClass -ceq "existing_conversation_candidate" -and
    $conversationHost -in @("chatgpt.com", "chat.openai.com") -and
    $threadId -match "^[A-Za-z0-9-]{8,128}$"
)
if ($routeClass -ceq "existing_conversation_candidate" -and -not $conversationCandidateValid) {
    $routeClass = "conversation_candidate_invariant_failed"
    $conversationHost = $null
    $threadId = $null
} elseif (-not $conversationCandidateValid) {
    # Invalid routes must never retain either half of a conversation candidate.
    $conversationHost = $null
    $threadId = $null
}

[pscustomobject]@{
    schema_version = 3
    observed_at_utc = [DateTime]::UtcNow.ToString("o")
    foreground_hwnd = ("0x{0:X}" -f $hwnd.ToInt64())
    foreground_window_still_active = $foregroundIdentityStable
    foreground_window_identity_stable = $foregroundIdentityStable
    process_id = $ownerPid
    process_name = $process.ProcessName
    foreground_process_start_time_utc = $processStartTimeUtc
    foreground_is_chrome = ($process.ProcessName -ieq "chrome")
    omnibox_count = $omniboxes.Count
    enumeration_node_limit = $enumerationNodeLimit
    enumeration_nodes_discovered = $enumerationNodesDiscovered
    enumeration_nodes_visited = $enumerationNodesVisited
    enumeration_truncated = $enumerationTruncated
    conversation_host = $conversationHost
    route_classification = $routeClass
    thread_id_candidate = $threadId
    # A URL-derived identifier is diagnostic evidence only, never thread identity proof.
    thread_id_candidate_is_trusted = $false
    thread_identity_verified = $false
    send_authorized = $false
    document_count = $documents.Count
    documents_discovered = $documentsDiscovered
    document_inventory_at_capacity = ($documents.Count -ge 20)
    document_inventory_truncated = $documentInventoryTruncated
    documents = @($documents)
    edit_control_count = $editControls.Count
    edit_controls_discovered = $editControlsDiscovered
    # Reaching the bounded Edit cap is observable even when exactly 40 controls exist.
    edit_inventory_at_capacity = ($editControls.Count -ge 40)
    # Truncation requires an incomplete global walk or observed controls omitted by the retention cap.
    edit_inventory_truncated = ($enumerationTruncated -or $editControlsDiscovered -gt $editControls.Count)
    edit_controls = @($editControls)
    read_only = $true
    focused_control_changed = $false
    message_sent = $false
    raw_url_emitted = $false
} | ConvertTo-Json -Depth 6
