# Slobodna Eva — Spiral cycle 222: stage confirmed-thread continuation through Bridge v2

## Finding

The repository already contains three separately tested pieces:
- provenance-checked confirmed thread state;
- a continuation adapter that derives `expected_thread_id` only from that state;
- a create-only staging Bridge v2 relay restricted to configured non-default request/result branches.

They were not yet composed. The ActivationConsumer remains separate and continues to use its existing launcher. No local UIA identity or real desktop send has been established.

## Isolated change

Added `staging_thread_continuation.py` to compose the existing adapter and relay:
- validate the supplied relay is the staging relay implementation;
- derive the expected thread ID from confirmed, non-stale state;
- create a schema-v2 `desktop_action` task with a fresh UUID and ten-minute expiry;
- submit through the relay's create-only API on its explicitly configured staging branches;
- accept only a matching `queued` receipt and exact task/branch correlation.

The function deliberately does not poll, wait, interact with the desktop, or claim execution. The existing relay's `get_status` remains the separate source of Bridge completion evidence.

## Regression coverage

Eight tests cover:
1. exact v2 task schema, action parameters and staging-only request branch;
2. `queued` versus Bridge-confirmed completion;
3. missing confirmed state;
4. stale confirmed state;
5. invalid text;
6. naive clock and invalid task ID;
7. rejection of a non-staging relay before state access;
8. conflicting task-ID reuse without overwrite.

## Safety boundary

- No ActivationConsumer wiring or launcher replacement.
- No local Bridge task was created and no desktop action was dispatched.
- No Chrome/UIA access, focus change, typing, Enter, navigation, or message send.
- No changes to stable Lenovo/Windows runtime, Bridge installation, scheduler, Chrome session, SQLite, Ollama or installed files.
- No change to `main`; this cycle is stacked on the existing Project 4 Spiral branch and remains Draft/unmerged.
- Free-only; no secrets, paid services, new dependencies or financial activity.
- `thread_identity_verified = false`, `send_authorized = false`, `message_sent = false` remain the current local acceptance boundary.

## Verification boundary

Unit tests and exact-head GitHub CI can validate task composition and relay contract behavior with injected storage. They cannot prove the live Lenovo UIA tree, current conversation identity, local Bridge approval, or successful message delivery. A separately supervised staging acceptance test remains mandatory before any consumer integration.

## Next step

After exact-head CI, audit and design a staging-only ActivationConsumer integration behind an explicit opt-in configuration, with no default activation behavior change. It must preserve the stable new-window launcher as a separate fallback-disabled path until independent thread identity and local UIA acceptance are proven. Do not install or activate this branch on the Lenovo host.
