# Slobodna Eva — Spiral cycle 258: cover module-scope control-flow suites

Cycle 257 introduced an AST-only module-scope class collector and proved that it detects a class shadowed inside an if suite while excluding function-local and nested-class definitions.

This cycle broadens the synthetic regression across module-level try/except/else/finally, with, for, while, and match suites as well as if. It also verifies that a class inside an async function and a nested class remain outside the module scope.

Test-only maintenance. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No live Bridge task is submitted. No new dependencies, secrets or paid services. Draft/unmerged; stacked on Spiral cycle 257, not main. Exact-head Python 3.10–3.14 and Windows CI required.
