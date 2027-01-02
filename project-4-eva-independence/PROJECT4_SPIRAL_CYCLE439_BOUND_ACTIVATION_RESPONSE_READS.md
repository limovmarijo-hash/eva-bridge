# Slobodna Eva — Spiral cycle 439: bound activation response-envelope reads

## Trigger

Cycle 438 bounded the durable response-receipt inbox, but the activation consumer still read its immediate PowerShell response envelope with `Path.read_text()` before validating the 30,000-character response body. Both the normal response path and the launcher-error recovery path therefore accepted an unbounded file allocation before parsing.

## Narrow correction

- Introduce a 512 KiB serialized response-envelope limit.
- Read at most limit + 1 bytes before UTF-8 decoding and JSON parsing.
- Reject oversized envelopes before decode/parse.
- Preserve duplicate-key rejection and nonstandard JSON constant rejection.
- Route both normal response handling and correlated post-launcher-error recovery through the same bounded reader.
- Keep the existing correlation ID, thread ID, response-text, and UI submission checks unchanged.

## Verification

The exact-head Project 4 workflow must pass all six jobs: Windows junction/PowerShell coverage and Python 3.10–3.14 unit/CLI checks. Focused tests cover exact-limit acceptance, oversized rejection, invalid UTF-8, duplicate JSON keys, and nonstandard constants. No live inbox, Bridge, desktop, UIA, ChatGPT, SQLite or Ollama access.

## Preservation

This is input-boundary hardening only. It does not change thread-identity trust, send authorization, the ten-minute reactivation model, or stable activation wiring. No local runtime, Bridge, scheduler, Chrome/UIA session, SQLite or Ollama changes. No credentials, paid services or new dependencies. Draft/unmerged, stacked on Spiral cycle 438 (#911). No merge to `main`.

## Identity boundary

A response envelope remains usable only after the existing event correlation and thread-ID checks succeed. A candidate URL is not identity proof. `thread_identity_verified` and `send_authorized` remain false until a separate, read-only identity-verification step is completed.
