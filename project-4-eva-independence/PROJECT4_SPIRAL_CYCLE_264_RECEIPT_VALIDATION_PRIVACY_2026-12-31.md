# Slobodna Eva — Spiral cycle 264: validate receipts and minimize public data

The previous activation consumer treated any file at `activations/<event_id>.json` as a completed acknowledgement. It did not parse or validate that file before suppressing another activation. A malformed, ambiguous, wrong-event, or tampered receipt could therefore be treated as valid completion. The idempotent publish path also used the default JSON parser, which silently accepts duplicate keys.

This cycle adds strict duplicate-key rejection and schema/event/status/timestamp validation before an existing receipt is accepted. A `response_received` receipt must contain a valid thread identifier and SHA-256 digest; if a legacy receipt contains its response body, the digest is checked against it. The same strict reader is used for idempotent publish checks.

A second privacy issue was found during the same receipt-boundary review: the repository is public, while newly published `response_received` receipts included the entire GPT response body. New public receipts now retain the response digest, thread identifier, status, correlation and timestamps, but not the response text. The response body remains in the local state file. Legacy receipts containing the body remain readable and are integrity-checked.

Synthetic regressions cover duplicate JSON keys, boolean schema versions, wrong event IDs, tampered response digests, valid legacy receipts, and valid privacy-minimized receipts. Existing activation, response capture, and retry behavior remain covered by the suite.

## Boundaries
Tested only through mocks and temporary directories. No live GPT activation, Bridge task, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama was used or changed. No local deployment, new dependency, secret or paid service. Draft/unmerged; stacked on Spiral cycle 263, not `main`.

## Verification required
- Focused activation-consumer tests and full Project 4 suite on Python 3.10–3.14.
- Windows unit tests and PowerShell validation.
- Inspect exact-head logs to prove the new receipt test was discovered and executed.

## Validation history

The first PR workflow run found a Python syntax error in the new test's multi-context-manager statement; the run failed before the receipt regression could execute. The statement was rewritten using parenthesized context managers and committed as the latest correction. The earlier failed run is not counted as a pass. A fresh exact-head CI run on the latest commit is still required before this cycle can be called verified.
