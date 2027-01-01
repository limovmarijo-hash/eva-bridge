# Slobodna Eva — Spiral cycle 174: pin canonical original conversation path

## Finding

The route classifier already compares the raw URI path from `Uri.OriginalString` with the normalized `AbsolutePath`, and rejects percent-escaped path characters before it can emit an existing-conversation candidate. However, the current source-contract suite does not pin this security-sensitive normalization guard.

## Isolated test-only increment

- Require the classifier to read the untouched URI string.
- Require percent-escaped paths to be rejected.
- Require an ordinal comparison between the original path and normalized absolute path.
- Require the rejection branch to precede the `/c/{id}` candidate match.
- Preserve the read-only probe, exact HTTPS host/origin rules, candidate-only semantics, and both false authorization flags.
- No production PowerShell behavior changes.

## Verification boundary

This is static source-contract coverage. It does not simulate every .NET URI normalization case, prove live Lenovo UIA timing, establish trusted conversation identity, or authorize sending. Exact-head Python 3.10–3.14 and Windows/PowerShell 5.1/7 CI are required.

No stable Lenovo runtime, Bridge, scheduler, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity. Draft/unmerged; stacked on Spiral cycle 173, not `main`.
