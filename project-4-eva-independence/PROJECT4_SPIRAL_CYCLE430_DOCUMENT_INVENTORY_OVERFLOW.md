# Slobodna Eva — Spiral cycle 430: distinguish Document inventory capacity from overflow

## Trigger

The existing-session UIA probe retains at most 20 Document controls. Its previous truncation flag treated exactly 20 observed/20 retained Documents as incomplete even when the global traversal completed and no Document was omitted. The Edit inventory already distinguishes exact capacity from actual overflow; the Document inventory should follow the same explicit contract.

## Narrow change

- Count every observed Document independently from the retained list.
- Keep the existing 20-Document retention bound.
- Expose `documents_discovered` and `document_inventory_at_capacity` as separate diagnostics.
- Mark `document_inventory_truncated` only when the global UIA traversal is incomplete or discovered Documents exceed retained Documents.
- Preserve same-process, exact-one RuntimeId matching and the existing fail-closed ancestry checks.
- Keep `thread_identity_verified` and `send_authorized` hard-coded false.

This changes only bounded read-only diagnostic accounting. It does not read page/composer text, interact with controls, focus, type, send, navigate, or alter the local Bridge/runtime.

## Verification

The exact-head Project 4 workflow must pass all six jobs: Windows PowerShell/junction coverage, PowerShell 5.1 parsing, and Python 3.10–3.14 unit/CLI checks. Do not mark the cycle verified until all six jobs pass on the final head.

## Preservation

No local runtime, Bridge, scheduler, Chrome/UIA session, SQLite, Ollama or installed-file changes. No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged; stacked directly on Spiral cycle 429 (#886). No merge to `main`.
