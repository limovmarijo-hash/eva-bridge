# Project 4 — Spiral cycle 262: reject ambiguous envelopes during launcher recovery

Cycle 261 hardened the normal response parser and the launcher-failure recovery parser against duplicate JSON keys and boolean schema versions. Its regression covered the normal response path, while the recovery branch had separate acceptance logic.

This cycle adds a focused regression for that second path. The test simulates a launcher exception after writing either a duplicate-correlation-key response or a boolean schema version. Both cases must remain failed, must not mark the response verified, and must never persist or publish response text.

Test-only maintenance. No production runtime, Bridge dispatch, ActivationConsumer behavior, scheduler, desktop automation, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No live Bridge task is submitted. No new dependencies, secrets or paid services. Draft/unmerged; stacked on Spiral cycle 261, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
