# Slobodna Eva — Spiral cycle 438: bound response-receipt reads

## Trigger

The confirmed-thread identity path consumes JSON receipts from the local GPT response inbox. The loader validated the decoded response text length, but called `Path.read_text()` before validation and therefore read an arbitrarily large file into memory. A malformed UTF-8 receipt could also raise `UnicodeDecodeError` outside the loader's skip-invalid-receipt path and abort scanning otherwise valid receipts.

These are input-boundary defects in the receipt path that supplies provenance for thread identity.

## Narrow correction

- Set a 512 KiB maximum serialized receipt size.
- Read at most the limit plus one byte from the file; reject an oversized receipt before decoding or JSON parsing.
- Catch Unicode decoding errors alongside filesystem and JSON errors, skipping only the malformed receipt.
- Preserve the existing response-text length, digest, event/path binding, correlation and timestamp validation.
- Keep identity persistence and acknowledgement ordering unchanged.

The bound accommodates the existing 30,000-character response limit, including JSON-escaped Unicode, while preventing unbounded reads.

## Verification

Run the complete six-job exact-head Project 4 workflow: Windows junction/PowerShell coverage and Python 3.10–3.14 unit/CLI checks. Focused tests cover exact-limit acceptance, over-limit rejection, and invalid UTF-8 isolation when a valid receipt is also present. No live inbox, Bridge, desktop, UIA, ChatGPT, SQLite or Ollama access is used.

## Preservation

This is a narrow receipt-input hardening change. It does not wire the staging identity/continuation path into stable activation, does not send messages, and does not change the ten-minute reactivation model. No local runtime, Bridge, scheduler, Chrome/UIA session, SQLite or Ollama changes. No credentials, paid services or new dependencies. Draft/unmerged, stacked on Spiral cycle 437 (#909). No merge to `main`.

## Identity boundary

A validated response receipt remains necessary but is not replaced by a URL-derived thread candidate. The existing fail-closed identity rules remain unchanged: thread identity is persisted only from a correlated `response_received` receipt whose response digest and thread ID validate.
