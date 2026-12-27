# Project 4 — Assistant recognition of EVA-created ChatGPT windows

Date: 2026-12-27

## Purpose

Prevent the assistant from misclassifying a successfully submitted EVA test message as an ordinary user-typed message or as an unverified Bridge attempt.

## User-visible end-to-end success signal

When the exact message below arrives as a new user message in the active ChatGPT conversation after an EVA new-window activation task:

`EVA test: novi prozor, tekst i Enter.`

the assistant MUST recognize it as the user-visible confirmation that the EVA-launched ChatGPT window/conversation was opened, EVA's own text was entered, and Enter submitted it.

The assistant must:
- acknowledge the new-window + text + Enter test as successful;
- not ask the user to confirm the same visible result again;
- not downgrade this observed success to "unverified" solely because a separate Bridge receipt has not yet been fetched;
- continue the Project 4 workflow from the successful checkpoint.

## Evidence levels — keep them distinct

1. **User-visible end-to-end confirmation:** the exact test message arrives in the active conversation following the EVA activation. This proves the requested user-visible workflow succeeded.
2. **Bridge telemetry:** task receipt, HWND, PID, window title, timestamps, text-entry state, and send state. This is additional technical evidence and may be inspected separately.
3. **Assistant response receipt:** whether a response was subsequently returned to EVA. This is a separate later-stage condition and is not required to recognize that the test message itself was sent.

Do not confuse missing telemetry with failure of the user-visible test.

## Change control

- Preserve checkpoint branch `checkpoint/project4-new-chat-enter-success-2026-12-27`.
- This recognition work is isolated on `eva/assistant-new-window-recognition-2026-12-27`.
- Do not modify or merge into `main`.
- Do not modify the stable Bridge, scheduled tasks, or existing Chrome windows for this assistant-side recognition rule.
- Keep secrets and personal data out of GitHub.
