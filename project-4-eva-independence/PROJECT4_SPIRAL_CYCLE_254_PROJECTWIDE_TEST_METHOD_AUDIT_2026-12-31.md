# Slobodna Eva — Spiral cycle 254: audit test-method uniqueness across the project suite

Cycle 253 fixed a confirmed duplicate method definition in the staging relay test class and added a local AST regression. That guard protected only one class in one file.

This cycle broadens the same non-production safeguard: the regression now parses every `test_*.py` module in the Project 4 test directory and verifies that each test class has unique `test_*` method names. This detects Python's silent class-body replacement behavior before it can hide a test from unittest discovery. It does not import or execute the inspected modules; it parses their source only.

No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No live Bridge task is submitted. No new dependencies, secrets, or paid services. Draft/unmerged; stacked on Spiral cycle 253, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
