# Slobodna Eva — Spiral cycle 223: keep staging submission free of result polling

## Finding

Cycle 222 composes confirmed thread state with the create-only Bridge v2 staging relay. Its submit helper must stop at a correlated `queued` receipt; it must not read the result branch or imply that the local Bridge completed the desktop action.

## Isolated regression

The in-memory Git adapter now records read operations. The exact-task submission test captures reads made during submission and requires exactly one read: the task path on the explicitly configured staging request branch. It rejects any result-branch read during submission. A later explicit status query remains a separate operation and is not part of this test's submission boundary.

## Safety boundary

Test-only Spiral increment. No ActivationConsumer wiring, local Bridge task, UIA/Chrome interaction, focus change, typing, Enter, navigation, message send, stable Lenovo/Windows runtime, scheduler, Chrome session, SQLite, Ollama or installed-file change. No permissions changed. `thread_identity_verified = false`, `send_authorized = false`, `message_sent = false`, and `read_only = true` remain unchanged. No local UIA execution is claimed. Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 222, not `main`.

## Verification boundary

The regression proves the helper's injected relay-call boundary in tests. It does not prove local Bridge execution, current ChatGPT thread identity, or message delivery. Exact-head Python 3.10–3.14 and Windows CI are required before considering any later integration.


# Slobodna Eva — Spiral cycle 224: audit explicit status-query branch reads

## Finding

Cycle 223 proved that submission reads only its create-only staging request path. The separate explicit status query must read the correlated task from the staging request branch and then the correlated result from the staging result branch, without touching default branches or unrelated paths.

## Isolated regression

The queued and successful status-query cases now independently capture relay reads and require exactly the ordered pair: the task path on `requests-v2`, followed by the result path on `results-v2`. This preserves the separation between submit and status operations.

## Safety boundary

Test-only Spiral increment. No ActivationConsumer wiring, local Bridge task, UIA/Chrome interaction, focus change, typing, Enter, navigation, message send, stable Lenovo/Windows runtime, scheduler, Chrome session, SQLite, Ollama or installed-file change. `thread_identity_verified = false`, `send_authorized = false`, `message_sent = false`, and `read_only = true` remain unchanged. No local UIA execution or delivery is claimed. Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 223, not `main`.
