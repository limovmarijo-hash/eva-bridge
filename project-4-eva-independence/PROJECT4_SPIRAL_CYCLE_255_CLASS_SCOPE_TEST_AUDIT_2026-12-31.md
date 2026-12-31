# Slobodna Eva — Spiral cycle 255: inspect class-scope test definitions through control flow

Cycle 254 extended the AST audit to every Project 4 test module, but its class-method collector inspected only direct class-body statements. Python also permits methods to be defined inside class-body control-flow suites such as `if`, `try`, `with`, and `match`; repeated names there can still silently replace earlier methods.

This cycle makes the AST collector traverse class-scope control-flow suites while deliberately stopping at method bodies and nested classes. A focused synthetic regression proves that a method nested under an `if` suite is counted alongside a same-named direct method. The project-wide duplicate-name audit then uses the same collector.

Test-only maintenance. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No live Bridge task is submitted. No new dependencies, secrets or paid services. Draft/unmerged; stacked on Spiral cycle 254, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
