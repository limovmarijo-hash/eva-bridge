function Get-EvaChatRouteClassification {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)]
        [System.Uri]$Uri
    )

    $conversationHost = $null
    $threadIdCandidate = $null

    if (-not $Uri.IsAbsoluteUri -or $Uri.Scheme -ne "https") {
        $routeClass = "non_https_or_relative"
    } elseif (-not $Uri.IsDefaultPort -or
        -not [string]::IsNullOrEmpty($Uri.UserInfo)) {
        $routeClass = "noncanonical_https_origin"
    } else {
        $conversationHost = $Uri.Host.ToLowerInvariant()
        if ($conversationHost -in @("chatgpt.com", "chat.openai.com")) {
            if ($Uri.AbsolutePath -match "^/c/([A-Za-z0-9-]{8,128})/?$") {
                $threadIdCandidate = $Matches[1]
                $routeClass = "existing_conversation_candidate"
            } elseif ($Uri.AbsolutePath -eq "/") {
                $routeClass = "chatgpt_home_or_new_chat"
            } else {
                $routeClass = "other_chatgpt_route"
            }
        } else {
            $routeClass = "non_chatgpt_https"
        }
    }

    return [pscustomobject]@{
        ConversationHost = $conversationHost
        RouteClass = $routeClass
        ThreadIdCandidate = $threadIdCandidate
    }
}
