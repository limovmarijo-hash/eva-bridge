# Slobodna Eva — Spiral cycle 424: cross-bind Edit ancestry to the Document inventory

## Trigger

Cycle 423 added a nearest-Document RuntimeId to each Edit control's bounded ancestry. A static review identified the next missing provenance link: the ancestor RuntimeId was not yet checked against the independently enumerated Document inventory. A path-local RuntimeId alone can be useful evidence, but it does not prove that the corresponding Document was actually observed as a Document control in the same probe inventory.

## Narrow read-only improvement

- Cross-match each Edit's nearest Document ancestor RuntimeId against the enumerated Document controls.
- Require the Document and Edit to report the same UIA process ID.
- Expose the observed match count and mark the inventory binding only when exactly one match exists.
- Treat a Document inventory at its 20-item cap as truncated for uniqueness purposes; no binding is accepted when the cap is reached.
- Keep the existing ancestor-complete and non-empty RuntimeId requirements.
- Keep RuntimeIds transient and diagnostic only. This is not a conversation/thread identity proof and grants no send authority.

## Verification boundary

Add source-contract regression for exact-one matching, same-process matching, capped-inventory fail-closed behavior, and preservation of the hard-coded false trust/identity/send flags. Exact-head Project 4 CI must pass all six jobs, including PowerShell 7 and Windows PowerShell 5.1 parsing.

This does not prove that a matched Document is the active ChatGPT conversation or that an Edit is its composer. It remains a read-only staging probe. A live Lenovo UIA observation remains separate and is not performed by this repository-only change.

## Preservation

No UI focus, typing, Enter, navigation, window/tab changes, message access, raw URL output, or local runtime execution. No stable Bridge, scheduler, Chrome session, SQLite, Ollama or installed-file changes. No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged; stacked directly on cycle 423 (#876). No merge to main.
