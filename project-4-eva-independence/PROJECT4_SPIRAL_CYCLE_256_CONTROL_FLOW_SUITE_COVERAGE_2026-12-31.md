# Slobodna Eva — Spiral cycle 256: cover class-scope control-flow suites

Cycle 255 extended the duplicate-test-method AST collector through class-body control-flow suites. This cycle broadens the synthetic regression to cover `if`, `try/except/else/finally`, `with`, `for`, `while`, and `match` suites, while asserting that function-local definitions and nested-class methods are not misattributed to the enclosing class.

The source-level uniqueness test now uses the same class-scope collector as the project-wide audit, preventing the focused guard from silently retaining a narrower definition of class methods.

Test-only maintenance. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No live Bridge task is submitted. No new dependencies, secrets or paid services. Draft/unmerged; stacked on Spiral cycle 255, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
