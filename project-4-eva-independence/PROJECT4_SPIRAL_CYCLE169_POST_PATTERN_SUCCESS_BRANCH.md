# Slobodna Eva — Spiral cycle 169: pin post-pattern success branch

## Finding
Cycle 168 adds post-ValuePattern owner and foreground revalidation. Its regression pins token ordering and failure classifications, but does not explicitly require the URI read to remain inside the final success branch. A future control-flow change could weaken fail-closed behavior while preserving token order.

## Isolated improvement
- Add a source-contract regression requiring both post-acquisition identity checks to precede the value read.
- Require the owner-change and foreground-change failure branches to remain ahead of the success branch.
- Require the URI value read to occur only after the final success `else`.
- Preserve `thread_identity_verified = false` and `send_authorized = false`.
- No production PowerShell behavior changes; the probe remains read-only.

## Verification boundary
This is static source-contract coverage plus the existing PowerShell parser/Windows CI. It does not simulate UIA provider timing, prove atomic identity, establish trusted conversation identity, prove live Lenovo timing, or authorize sending.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity. Draft/unmerged; stacked on Spiral cycle 168, not main.
