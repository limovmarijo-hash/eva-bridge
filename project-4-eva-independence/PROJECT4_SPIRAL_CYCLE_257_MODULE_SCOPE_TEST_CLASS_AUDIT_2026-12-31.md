# Slobodna Eva — Spiral cycle 257: audit module-scope test class shadowing

Cycle 256 broadened the AST guard so duplicate test methods hidden inside class-scope control-flow suites cannot silently replace one another. The next scope boundary is the module: Python also permits a later class definition to replace an earlier class binding, potentially hiding an entire test class.

This cycle adds a module-scope class collector that follows module-level control-flow suites while deliberately excluding function-local and nested-class definitions. A synthetic regression proves that a class nested in an `if` suite and a later direct class with the same name are both detected, while local and nested classes are not misattributed to module scope. The project-wide test audit checks every `test_*.py` module for duplicate module-scope class names.

Test-only maintenance. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No live Bridge task is submitted. No new dependencies, secrets or paid services. Draft/unmerged; stacked on Spiral cycle 256, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
