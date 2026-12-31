# Slobodna Eva — Spiral cycle 253: detect duplicate test method definitions

A source audit of the cycle 252 relay test module found one test method name defined twice. Python class construction silently replaced the first definition with the second, so the declared method count overstated the number of independently collected tests.

This cycle removes the redundant earlier definition and adds a small AST-based regression that asserts test method names in `StagingBridgeTaskRelayTests` are unique. The surviving escaped-unpaired-surrogate request-key test remains intact.

Test-only maintenance. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No task is submitted to the live Bridge. The regression inspects only its own test source file.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 252, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
