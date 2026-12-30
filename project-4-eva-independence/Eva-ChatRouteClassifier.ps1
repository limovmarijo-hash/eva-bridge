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
            # System.Uri can normalize escaped unreserved path characters (for
            # example %61 to 'a') and dot segments before AbsolutePath is read.
            # Compare the untouched path from OriginalString so normalization
            # cannot turn a noncanonical input into a conversation candidate.
            $originalPathMatch = [regex]::Match(
                $Uri.OriginalString,
                '^https://[^/?#]*(?<path>/[^?#]*)?(?:[?#]|$)',
                [System.Text.RegularExpressions.RegexOptions]::IgnoreCase
            )
            $originalPath = $null
            if ($originalPathMatch.Success) {
                $originalPath = $originalPathMatch.Groups["path"].Value
                if ([string]::IsNullOrEmpty($originalPath)) {
                    $originalPath = "/"
                }
            }

            if (-not $originalPathMatch.Success -or
                $originalPath.Contains("%") -or
                -not [string]::Equals(
                    $originalPath,
                    $Uri.AbsolutePath,
                    [System.StringComparison]::Ordinal
                )) {
                $routeClass = "noncanonical_chatgpt_path"
            } elseif ($Uri.AbsolutePath -match "^/c/([A-Za-z0-9-]{8,128})/?$") {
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
