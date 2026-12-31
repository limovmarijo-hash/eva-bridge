# Project 4 — Slobodna EVA
## Latest known-good baseline: real new-chat + text entry + Enter send

**Checkpoint date:** 2026-12-27 (Europe/Zagreb)  
**Status:** USER-CONFIRMED END-TO-END SUCCESS  
**Task ID:** `18d2dfa7eed2bb62003c80135a507517`

### Canonical successful test

Exact test message:
`EVA REALNI TEST 27.12.2026.: novi ChatGPT prozor, unos poruke i slanje tipkom Enter. ID: 18d2dfa7eed2bb62003c80135a507517`

The user directly confirmed that this real test succeeded and completed significantly faster than previous attempts.

Successful sequence, as confirmed by the user:
1. A new ChatGPT window/conversation opened.
2. The complete exact test message was entered.
3. Enter submitted the message.
4. The message appeared in the new conversation.

This is direct user confirmation of the visible end-to-end behavior. The speed improvement is the user's comparative observation; no numeric timing benchmark or independent local-machine trace is claimed here.

### Baseline designation

This checkpoint supersedes the earlier behavioral checkpoint as the **latest preferred known-good behavioral baseline** for future Project 4 new-ChatGPT-window activation tests.

Use this exact test/task as the reference when evaluating future changes to:
- opening a new ChatGPT window;
- identifying/focusing the correct ChatGPT window and composer;
- entering the complete message;
- submitting with Enter.

Preserve the successful implementation/configuration that produced this result. Do not replace it with an unverified variant. Future experiments must be isolated on a separate development branch or staging copy and compared against this baseline.

### Safety and change-control

- Repository: `limovmarijo-hash/eva-bridge`
- Baseline branch: `checkpoint/project4-new-chat-enter-success-2026-12-27-latest`
- Earlier checkpoint branch remains preserved and unchanged: `checkpoint/project4-new-chat-enter-success-2026-12-27`
- Do not modify or merge into `main`.
- Do not overwrite either checkpoint branch.
- Do not alter the stable Bridge, existing scheduled tasks, Chrome windows, or unrelated Project 1–3 workflows as part of experiments.
- Keep secrets, credentials, private memory, and live personal data out of GitHub.
- This is a behavioral/source checkpoint, not a full machine image. It does not claim capture of local Windows files, active process state, Task Scheduler state, local staging configuration, or the live SQLite database.
- For recovery, compare the working development state against this branch and restore only the required Project 4 source/configuration files; do not blindly replace local configuration or databases.

### Future acceptance test

A future candidate preserves this baseline only if the full end-to-end sequence is visibly confirmed again: new ChatGPT window, complete message entered, Enter sends it, and the sent message is visible in that new conversation. Record execution time separately if a measurable speed comparison is desired.

### Provenance

The task request was found in the GitHub task queue `limovmarijo-hash/eva-local-bridge`, branch `requests-v2`, path `requests-v2/18d2dfa7eed2bb62003c80135a507517.json`. The user subsequently confirmed the test succeeded and was substantially faster. This checkpoint records that confirmation without claiming an independently retrieved Bridge result receipt.
