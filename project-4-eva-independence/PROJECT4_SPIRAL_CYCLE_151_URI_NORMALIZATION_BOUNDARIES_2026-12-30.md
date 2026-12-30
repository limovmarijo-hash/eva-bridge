# Slobodna Eva — Spiral cycle 151: URI normalization boundary regressions

## Independent finding

The first expanded runtime run exposed a real normalization gap: .NET System.Uri normalized the percent-encoded unreserved character %61 in a path to the literal character a before the classifier inspected AbsolutePath. The classifier therefore accepted a noncanonical raw path as an existing-conversation candidate. The regression failed on PowerShell 7 and was retained as a required behavior test.

## Isolated correction

- Compare the untouched path extracted from Uri.OriginalString with the normalized Uri.AbsolutePath using ordinal equality before classifying a ChatGPT route.
- Reject the route as noncanonical when the original path is unavailable or differs after URI normalization.
- Preserve exact-host matching, HTTPS/default-port checks, user-info rejection, and candidate-only semantics.
- Keep runtime coverage for uppercase canonical host, trailing-dot host, unapproved subdomain, encoded slash, encoded unreserved identifier character, short identifiers, dot-segment normalization, and query/fragment behavior.
- Run the same 16 behavior cases under PowerShell 7 and Windows PowerShell 5.1.

## Safety and scope

The classifier remains pure and candidate-only. A route candidate is not proof of thread identity and never authorizes sending. No UIA interaction, focus changes, clicks, typing, sends, navigation, window/tab changes, page/composer/response content reads, raw URL output, or process launches. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies.

Draft/unmerged; stacked on Spiral cycle 150, not main. Exact-head Python 3.10–3.14 and Windows PowerShell 5.1/7 CI required. The initial CI failure was a useful regression discovery, not a passing result; no success is claimed until the corrected head completes all jobs.
