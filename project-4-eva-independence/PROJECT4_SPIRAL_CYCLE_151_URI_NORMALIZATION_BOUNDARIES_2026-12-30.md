# Slobodna Eva — Spiral cycle 151: URI normalization boundary regressions

## Independent review

Cycle 150 moved the canonical HTTPS origin classifier into a pure PowerShell helper and exercised eight normal and hostile URI forms under PowerShell 7 and Windows PowerShell 5.1. The next verification gap is normalization at the boundary between the raw URI string and System.Uri properties consumed by the classifier.

## Isolated change

- Extend the existing behavior suite with exact-host boundary cases (uppercase canonical host, trailing-dot host, and unapproved subdomain).
- Verify encoded slash and encoded identifier characters cannot become conversation candidates.
- Verify short identifiers and dot-segment-normalized paths remain non-candidates.
- Pin that query and fragment components do not alter the already-matched canonical conversation path.
- Keep the production classifier unchanged unless a regression demonstrates an actual defect; avoid speculative production changes.

## Safety and scope

The classifier remains pure and candidate-only. No UIA interaction, focus changes, clicks, typing, sends, navigation, window/tab changes, page/composer/response content reads, raw URL output, or process launches. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies.

Draft/unmerged; stacked on Spiral cycle 150, not main. Exact-head Python 3.10–3.14 and Windows PowerShell 5.1/7 CI required. No success is claimed until CI completes.
