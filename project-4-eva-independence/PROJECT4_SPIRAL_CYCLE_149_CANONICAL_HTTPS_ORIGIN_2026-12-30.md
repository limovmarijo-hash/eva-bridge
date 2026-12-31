# Slobodna Eva — Spiral cycle 149: require a canonical HTTPS origin for conversation candidates

## Independent finding

Cycle 148 bounds UIA discovery globally and fails closed on incomplete enumeration. A separate review of the read-only route classifier found that it accepted any HTTPS URI whose parsed hostname matched `chatgpt.com` or `chat.openai.com`, even when the URI supplied a non-default port or embedded user-info credentials. The hostname check alone therefore did not establish the canonical HTTPS origin expected for a candidate route.

## Isolated correction

- Require the parsed HTTPS URI to use its default port.
- Reject URI user-info before examining the hostname or extracting a conversation identifier.
- Classify rejected HTTPS origins as `noncanonical_https_origin`.
- Preserve exact host allowlisting, strict conversation-path matching, candidate-only semantics, and all read-only UIA boundaries.

## Regression

Add source-contract coverage requiring the canonical-origin guard to occur before host matching and candidate extraction. This protects the ordering that prevents noncanonical origins from producing a thread-ID candidate.

## Safety boundary

The probe remains read-only. No focus changes, clicks, typing, sends, navigation, window/tab changes, page/composer/response content reads, raw URL output, or process launches. A conversation route remains an untrusted candidate, never identity proof or send authorization.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or user content access.

Draft/unmerged; stacked on Spiral cycle 148, not main. CI proves portable tests and PowerShell syntax only, not live Lenovo UIA behavior.
