# Slobodna Eva — Spiral cycle 260: audit async test-method shadowing

The project-wide duplicate-test-method guard must recognize both synchronous and asynchronous unittest-style methods. The collector already handles `ast.AsyncFunctionDef`; this cycle adds a focused regression proving that two same-named async test methods in separate class suites are both collected, while an async function nested inside a test method remains excluded as a separate scope.

This protects against Python silently replacing an earlier async test method with a later definition and confirms the scope boundary for nested async functions. The test uses syntax supported by Python 3.10 and later.

Test-only maintenance. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No live Bridge task is submitted. No new dependencies, secrets or paid services. Draft/unmerged; stacked on Spiral cycle 259, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
