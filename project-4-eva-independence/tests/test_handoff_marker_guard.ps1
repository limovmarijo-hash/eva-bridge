$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Launcher = Join-Path $RepoRoot 'Start-Eva-HandoffActivation.ps1'
$Tokens = $null
$ParseErrors = $null
$Ast = [System.Management.Automation.Language.Parser]::ParseFile($Launcher, [ref]$Tokens, [ref]$ParseErrors)
if ($ParseErrors.Count -gt 0) { throw "Launcher parse failed: $($ParseErrors[0].Message)" }
$FunctionAst = $Ast.Find({ param($Node) $Node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $Node.Name -eq 'Get-CorrelatedResponseText' }, $true)
if (-not $FunctionAst) { throw 'Get-CorrelatedResponseText was not found in launcher.' }
. ([scriptblock]::Create($FunctionAst.Extent.Text))
$begin = 'EVA_GPT_RESPONSE_BEGIN:9e8e1f1d-a904-4136-9eb0-70766dfa5595'
$end = 'EVA_GPT_RESPONSE_END:9e8e1f1d-a904-4136-9eb0-70766dfa5595'
$nl = [Environment]::NewLine
$promptOnly = "User prompt $begin Na samom kraju, kao zaseban zadnji redak, ispiši $end. More instructions."
$result = Get-CorrelatedResponseText -PageText $promptOnly -BeginMarker $begin -EndMarker $end
if ($null -ne $result) { throw 'Prompt-only marker pair was incorrectly accepted as an assistant response.' }
$complete = $promptOnly + $nl + "Assistant: $begin" + $nl + 'Verified assistant report' + $nl + $end
$result = Get-CorrelatedResponseText -PageText $complete -BeginMarker $begin -EndMarker $end
if ($result -cne 'Verified assistant report') { throw "Expected assistant body, received: '$result'" }
$missingEnd = $promptOnly + $nl + "Assistant: $begin" + $nl + 'Incomplete response'
$result = Get-CorrelatedResponseText -PageText $missingEnd -BeginMarker $begin -EndMarker $end
if ($null -ne $result) { throw 'An incomplete assistant marker pair was accepted.' }
$emptyBody = $promptOnly + $nl + "Assistant: $begin" + $nl + '  ' + $nl + $end
$result = Get-CorrelatedResponseText -PageText $emptyBody -BeginMarker $begin -EndMarker $end
if ($null -ne $result) { throw 'An empty assistant response was accepted.' }
Write-Output 'Handoff marker provenance tests passed (4 cases).'
