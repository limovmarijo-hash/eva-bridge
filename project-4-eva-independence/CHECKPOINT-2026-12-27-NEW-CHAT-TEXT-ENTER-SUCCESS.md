# Project 4 — Slobodna EVA
## Known-good checkpoint: new ChatGPT window + text + Enter
**Checkpoint date:** 2026-12-27  
**Status:** USER-CONFIRMED SUCCESS

### Verified behavior
The user confirmed in the live ChatGPT conversation that the following complete sequence succeeded:
1. A new ChatGPT window/conversation was opened.
2. The complete test message was entered into that new window.
3. Enter was executed.
4. The message was sent and is visible in the new conversation.

Exact test message:
`EVA test: novi prozor, tekst i Enter.`

This is a user-observed end-to-end success, not merely a code-level or simulated test. The confirmation was given by Marijo on 2026-12-27 after the new conversation displayed the successfully submitted message.

### Source baseline for this checkpoint
This checkpoint branch was created from:
- Repository: `limovmarijo-hash/eva-bridge`
- Source branch: `eva/fix-active-chatgpt-composer-2026-12-27-v2`
- Checkpoint branch: `checkpoint/project4-new-chat-enter-success-2026-12-27`

The checkpoint branch preserves the source branch contents as they existed when the branch was created. This record does not claim that a complete local-machine image, Windows Task Scheduler state, local bridge staging directory, secrets, or live SQLite database was captured.

### Recovery / change-control rules
- Treat this checkpoint as the known-good behavioral baseline for Project 4.
- Before any further modification to the new-window / active-composer / text-entry / Enter path, create a separate backup or development branch.
- Do not modify or merge into `main`.
- Do not overwrite the checkpoint branch.
- Do not change the stable Bridge, existing scheduled tasks, Chrome windows, or unrelated Project 1–3 workflows as part of Project 4 experiments.
- Keep secrets, credentials, private memory, and live personal data out of GitHub.
- For a recovery, compare the working branch with this checkpoint branch and restore only the required Project 4 source files; do not blindly replace local configuration or databases.
- After restoring, repeat the exact end-to-end test above and verify that the sent message is visible in the newly opened conversation.

### Remaining capture work
A complete machine-level rollback point still requires a local backup of the currently working staging source/configuration and a safe database export/verification. Do not copy a live SQLite database while EVA is writing to it; use the project's supported export/verify procedure or stop EVA cleanly first. Preserve existing database WAL/SHM files; do not delete them manually.

### Significance
This is the first user-confirmed successful end-to-end checkpoint for opening a new ChatGPT window, entering the full message, and submitting it with Enter in this development cycle. Future changes must preserve this behavior.
