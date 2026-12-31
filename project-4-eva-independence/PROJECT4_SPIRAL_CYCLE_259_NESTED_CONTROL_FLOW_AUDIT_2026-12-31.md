# Slobodna Eva — Spiral cycle 259: recurse through nested control-flow suites

Cycle 258 covers module-scope class definitions across each supported control-flow suite individually. This follow-up verifies recursive traversal when those suites are nested inside one another, for both module-scope classes and class-scope test methods.

A synthetic AST fixture nests try/with inside if, and a class-scope test method inside if/try. It also confirms function-local classes remain excluded. This guards against a shallow collector that passes isolated-suite tests but misses deeper definitions.

Test-only maintenance. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No live Bridge task is submitted. No new dependencies, secrets or paid services. Draft/unmerged; stacked on Spiral cycle 258, not main. Exact-head Python 3.10–3.14 and Windows CI required.
