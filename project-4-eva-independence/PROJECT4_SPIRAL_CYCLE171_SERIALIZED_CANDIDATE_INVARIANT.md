# Slobodna Eva — Spiral cycle 171: enforce serialized conversation-candidate invariant

## Finding
Cycle 170 clears both candidate fields when URI reading or route classification throws. Other branches also fail closed, but the final output object had no single last-line invariant ensuring that a thread candidate can only survive when the route classification, approved host, and candidate syntax agree.

## Isolated correction
- Add a final serialization guard after foreground identity revalidation and before output construction.
- Retain a thread candidate only for `existing_conversation_candidate`, one of the two approved ChatGPT hosts, and an 8–128 character URL-derived identifier matching the existing route grammar.
- Clear any thread candidate for every non-candidate route.
- If the route claims a candidate but fails the invariant, clear both host and candidate and classify it as `conversation_candidate_invariant_failed`.
- Add a source-contract regression requiring the complete guard before serialization.

## Safety boundary
The probe remains read-only. URL-derived candidates remain untrusted; `thread_identity_verified = $false` and `send_authorized = $false` remain unchanged. This does not prove live Lenovo UIA timing, trusted conversation identity, end-to-end activation, or authorize sending.

No stable Lenovo runtime, Bridge, scheduler, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity. Draft/unmerged; stacked on Spiral cycle 170, not main.
