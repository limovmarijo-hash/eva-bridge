# Slobodna Eva — Spiral cycle 423: bind Edit controls to Document ancestry

## Finding

The cycle-422 read-only audit found that the existing-session probe inventories Document and Edit controls independently. It records bounded parent paths, but does not expose a direct structural join between an Edit control and its nearest Document ancestor. This makes later review of the active conversation's composer candidate harder and can leave the browser document/control relationship ambiguous.

## Narrow staging-only improvement

- Capture the optional UIA RuntimeId for each element in the bounded parent ancestry.
- For each Edit control, record the RuntimeId of its nearest Document ancestor when present.
- Mark the structural binding present only when the parent walk completed and a non-empty Document RuntimeId was observed.
- Keep RuntimeIds explicitly transient provider metadata; they are not durable thread IDs or identity proof.
- Preserve the probe's read-only behavior, bounded traversal, foreground-window revalidation and non-sensitive output allowlist.
- Keep `thread_id_candidate_is_trusted`, `thread_identity_verified`, and `send_authorized` hard-coded false.

## Verification boundary

The source-contract regression checks that the Document ancestor binding is present and that the trust/send flags remain false. The existing Project 4 CI also parses the PowerShell probe under PowerShell 7 and Windows PowerShell 5.1 and runs the portable probe-contract suite.

This does not prove which Document is the active ChatGPT conversation, that the Edit is the actual composer, or that same-thread reactivation works on the Lenovo. A live, read-only staging observation is still required. No send test is authorized by this cycle.

## Scope and preservation

Probe metadata and static regression only. No UIA focus, click, typing, Enter, navigation, tab/window changes, message access, raw URL output, or local runtime execution. No stable Bridge, scheduler, Chrome session, SQLite, Ollama or installed-file changes. No Project 2 changes, credentials, paid services, new dependencies or merge to `main`.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 422 (#874).
