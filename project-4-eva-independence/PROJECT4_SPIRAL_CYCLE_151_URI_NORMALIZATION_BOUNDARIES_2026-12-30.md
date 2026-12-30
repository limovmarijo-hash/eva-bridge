# Slobodna Eva — Spiral cycle 151: URI normalization boundary regressions

## Independent finding

The expanded runtime suite exposed a real normalization gap: PowerShell 7/.NET System.Uri normalized the percent-encoded unreserved character %61 in a path to the literal character a before the classifier inspected AbsolutePath. Windows PowerShell 5.1/.NET Framework preserved the escape and produced a different classification for the same input. A route classifier must not vary across the supported runtimes or accept noncanonical paths.

## Isolated correction

- Extract the untouched path from Uri.OriginalString and compare it with Uri.AbsolutePath using ordinal equality before candidate extraction.
- Reject any percent-encoded path and any raw path that differs from the normalized path. This makes the behavior consistent across PowerShell 7 and Windows PowerShell 5.1, including encoded unreserved characters, encoded separators, and dot-segment normalization.
- Preserve exact-host matching, HTTPS/default-port checks, user-info rejection, and candidate-only semantics.
- Keep runtime coverage for uppercase canonical host, trailing-dot host, unapproved subdomain, encoded slash, encoded unreserved identifier character, short identifiers, dot-segment normalization, and query/fragment behavior.
- Run the same 16 behavior cases under PowerShell 7 and Windows PowerShell 5.1.

## Safety and scope

The classifier remains pure and candidate-only. A route candidate is not proof of thread identity and never authorizes sending. No UIA interaction, focus changes, clicks, typing, sends, navigation, window/tab changes, page/composer/response content reads, raw URL output, or process launches. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies.

Draft/unmerged; stacked on Spiral cycle 150, not main. Exact-head Python 3.10–3.14 and Windows PowerShell 5.1/7 CI required. Initial CI failures were retained as regression findings and fixed; no success is claimed until the corrected head completes all jobs.
