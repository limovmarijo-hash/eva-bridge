$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "..\Eva-ChatRouteClassifier.ps1")

$cases = @(
    @{
        Name = "canonical conversation"
        Url = "https://chatgpt.com/c/abcdefgh-1234"
        RouteClass = "existing_conversation_candidate"
        ThreadId = "abcdefgh-1234"
    },
    @{
        Name = "explicit default HTTPS port"
        Url = "https://chat.openai.com:443/c/abcdefgh-1234"
        RouteClass = "existing_conversation_candidate"
        ThreadId = "abcdefgh-1234"
    },
    @{
        Name = "non-default HTTPS port"
        Url = "https://chatgpt.com:444/c/abcdefgh-1234"
        RouteClass = "noncanonical_https_origin"
        ThreadId = $null
    },
    @{
        Name = "embedded user-info"
        Url = "https://user:secret@chatgpt.com/c/abcdefgh-1234"
        RouteClass = "noncanonical_https_origin"
        ThreadId = $null
    },
    @{
        Name = "unapproved host"
        Url = "https://chatgpt.example/c/abcdefgh-1234"
        RouteClass = "non_chatgpt_https"
        ThreadId = $null
    },
    @{
        Name = "ChatGPT home"
        Url = "https://chatgpt.com/"
        RouteClass = "chatgpt_home_or_new_chat"
        ThreadId = $null
    },
    @{
        Name = "noncanonical conversation path"
        Url = "https://chatgpt.com/c/abcdefgh-1234/extra"
        RouteClass = "other_chatgpt_route"
        ThreadId = $null
    },
    @{
        Name = "plain HTTP"
        Url = "http://chatgpt.com/c/abcdefgh-1234"
        RouteClass = "non_https_or_relative"
        ThreadId = $null
    }
)

foreach ($case in $cases) {
    $actual = Get-EvaChatRouteClassification -Uri ([System.Uri]$case.Url)
    if ($actual.RouteClass -ne $case.RouteClass) {
        throw ("{0}: expected route {1}, got {2}" -f $case.Name, $case.RouteClass, $actual.RouteClass)
    }
    if ($actual.ThreadIdCandidate -ne $case.ThreadId) {
        throw ("{0}: unexpected thread candidate" -f $case.Name)
    }
}
Write-Host ("Chat route classifier behavior passed: {0} cases" -f $cases.Count)
