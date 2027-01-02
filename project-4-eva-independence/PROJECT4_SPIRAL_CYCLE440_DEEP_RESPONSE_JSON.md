# Slobodna Eva — Spiral cycle 440: normalize deeply nested response JSON

## Trigger

Cycle 439 bounds activation response-envelope reads to 512 KiB and rejects malformed UTF-8, duplicate JSON keys and nonstandard constants. A bounded document can still contain extreme JSON nesting: Python's JSON decoder may raise `RecursionError`, which is not normalized by the response reader's existing malformed-input contract. In the ordinary response path this bypasses the narrow invalid-envelope handler and can leave the event in its claimed state.

## Narrow correction

- Normalize JSON decoder `RecursionError` to the existing `ValueError` invalid-input path inside the shared bounded response reader.
- Keep the 512 KiB byte cap and all correlation, thread-ID, response-text and submission checks unchanged.
- Add a deterministic deeply nested JSON regression whose serialized size remains below the byte cap.
- Both normal response handling and launcher-error recovery use the same helper, so the correction applies to both paths.

## Verification

The exact-head Project 4 workflow must pass Windows junction/PowerShell coverage and Python 3.10–3.14 tests. No live inbox, Bridge, desktop, UIA, ChatGPT, SQLite or Ollama access.

## Preservation

Input-boundary hardening only. No local runtime, Bridge, scheduler, Chrome/UIA session, SQLite or Ollama changes. Thread identity remains unverified and sending remains unauthorized. No credentials, paid services or new dependencies. Draft/unmerged; no merge to `main`.

## Parent

Stacked directly on Spiral cycle 439 (#913), commit `a44452cd6aab849c980d360d0ea1844aba7f0031`.
