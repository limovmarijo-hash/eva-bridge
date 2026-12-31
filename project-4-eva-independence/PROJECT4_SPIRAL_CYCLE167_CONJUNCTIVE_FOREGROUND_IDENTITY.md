# Slobodna Eva — Spiral cycle 167: require conjunctive foreground identity

## Finding
Cycle 166 pins the complete second foreground HWND/PID/process-name/process-start-time gate before ValuePattern acquisition. Its ordering assertion did not explicitly pin the Boolean relationship between the final process-name and process-start-time comparisons. A future regression that changed the conjunction to a disjunction could therefore satisfy token-order checks while weakening the identity gate.

## Isolated improvement
- Add a static source-contract regression that extracts the second foreground identity predicate.
- Require the captured process name AND the process start time to match.
- Explicitly reject an OR-based predicate.
- Preserve the existing fail-closed exception path and all existing ordering assertions.
- No production PowerShell behavior changes.

## Verification boundary
This is source-contract coverage only. It does not simulate UI Automation provider timing, prove an atomic foreground read, establish trusted conversation identity, or authorize sending. thread_identity_verified and send_authorized remain false. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity.

Draft/unmerged; stacked on Spiral cycle 166, not main.
