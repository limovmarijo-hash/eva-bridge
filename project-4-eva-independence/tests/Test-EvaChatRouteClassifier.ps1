$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "..\Eva-ChatRouteClassifier.ps1")

$maxThreadId = "a" * 128
$overlongThreadId = "a" * 129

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
        Name = "empty path with query and fragment"
        Url = "https://chatgpt.com?view=compact#top"
        RouteClass = "chatgpt_home_or_new_chat"
        ThreadId = $null
    },
    @{
        Name = "bare origin with empty path"
        Url = "https://chatgpt.com"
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
        Name = "uppercase canonical host"
        Url = "https://CHATGPT.COM/c/abcdefgh-1234"
        RouteClass = "existing_conversation_candidate"
        ThreadId = "abcdefgh-1234"
    },
    @{
        Name = "trailing-dot host"
        Url = "https://chatgpt.com./c/abcdefgh-1234"
        RouteClass = "non_chatgpt_https"
        ThreadId = $null
    },
    @{
        Name = "unapproved subdomain"
        Url = "https://evil.chatgpt.com/c/abcdefgh-1234"
        RouteClass = "non_chatgpt_https"
        ThreadId = $null
    },
    @{
        Name = "encoded slash in conversation path"
        Url = "https://chatgpt.com/c/abcdefgh-1234%2Fextra"
        RouteClass = "noncanonical_chatgpt_path"
        ThreadId = $null
    },
    @{
        Name = "encoded identifier character"
        Url = "https://chatgpt.com/c/%61bcdefgh-1234"
        RouteClass = "noncanonical_chatgpt_path"
        ThreadId = $null
    },
    @{
        Name = "short conversation identifier"
        Url = "https://chatgpt.com/c/short"
        RouteClass = "other_chatgpt_route"
        ThreadId = $null
    },
    @{
        Name = "minimum-length conversation identifier"
        Url = "https://chatgpt.com/c/abcdefgh"
        RouteClass = "existing_conversation_candidate"
        ThreadId = "abcdefgh"
    },
    @{
        Name = "maximum-length conversation identifier"
        Url = "https://chatgpt.com/c/$maxThreadId"
        RouteClass = "existing_conversation_candidate"
        ThreadId = $maxThreadId
    },
    @{
        Name = "identifier one character below minimum"
        Url = "https://chatgpt.com/c/abcdefg"
        RouteClass = "other_chatgpt_route"
        ThreadId = $null
    },
    @{
        Name = "identifier one character above maximum"
        Url = "https://chatgpt.com/c/$overlongThreadId"
        RouteClass = "other_chatgpt_route"
        ThreadId = $null
    },
    @{
        Name = "uppercase ASCII conversation identifier"
        Url = "https://chatgpt.com/c/ABCDEFGH-1234"
        RouteClass = "existing_conversation_candidate"
        ThreadId = "ABCDEFGH-1234"
    },
    @{
        Name = "underscore is outside identifier character set"
        Url = "https://chatgpt.com/c/abcdefg_1234"
        RouteClass = "other_chatgpt_route"
        ThreadId = $null
    },
    @{
        Name = "dot-segment path normalization"
        Url = "https://chatgpt.com/c/abcdefgh-1234/../settings"
        RouteClass = "noncanonical_chatgpt_path"
        ThreadId = $null
    },
    @{
        Name = "query and fragment do not change path identity candidate"
        Url = "https://chatgpt.com/c/abcdefgh-1234?view=compact#top"
        RouteClass = "existing_conversation_candidate"
        ThreadId = "abcdefgh-1234"
    },
    @{
        Name = "encoded dot-segment normalization"
        Url = "https://chatgpt.com/c/abcdefgh-1234/%2e%2e/settings"
        RouteClass = "noncanonical_chatgpt_path"
        ThreadId = $null
    },
    @{
        Name = "backslash authority-path normalization"
        Url = "https://chatgpt.com/c/abcdefgh-1234\settings"
        RouteClass = "noncanonical_chatgpt_path"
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
