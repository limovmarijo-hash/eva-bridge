# Slobodna Eva — Spiral cycle 170: clear partial route candidates on errors

## Finding
Cycle 169 pins the URI value read inside the final post-ValuePattern identity success branch. A remaining fail-closed gap exists in the enclosing exception handler: if URI parsing or route classification throws after one candidate field has been assigned, the handler changes the route classification but previously did not explicitly clear both candidate fields.

## Isolated correction
- On any exception in the ValuePattern URI read/classification block, set the route classification to `omnibox_value_unavailable`.
- Explicitly clear both `$conversationHost` and `$threadId` in that catch branch.
- Add a source-contract regression requiring both clears before output serialization.
- Preserve read-only behavior, `thread_identity_verified = $false`, and `send_authorized = $false`.

## Verification boundary
This is a narrow fail-closed PowerShell correction plus static source-contract coverage. Exact-head Python 3.10–3.14 and Windows/PowerShell 5.1/7 CI must pass before this cycle is treated as verified. It does not prove live Lenovo UIA timing, trusted conversation identity, end-to-end activation, or authorize sending.

No stable Lenovo runtime, Bridge, scheduler, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity. Draft/unmerged; stacked on Spiral cycle 169, not main.
