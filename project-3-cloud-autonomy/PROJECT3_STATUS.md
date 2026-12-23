# Project 3 — implementation status

Last updated: 2026-12-23

## Isolation
- All work remains on `project-3-cloud-autonomy`.
- `main`, root `EVA_CONTEXT.md`, and the Windows automation have not been changed.
- No Cloudflare account, resource, secret, token, or payment setting has been created or modified.

## v0.2 — event-driven continuity
- Replaced the six-hour Cron as primary scheduler with Cloudflare Queue producer/consumer self-chaining.
- A successful cycle publishes the deterministic successor trigger; the Queue invokes the next Worker cycle immediately after delivery.
- A retry after a successful D1 commit checks the stored cycle status and can republish the successor without repeating AI inference.
- Queue consumer uses batch size 1 and `max_concurrency=1`; failed messages after five retries are sent to a dead-letter queue.
- Added authenticated `POST /start` and `POST /pause`; a bearer secret is required and is not stored in Git.
- Added `chain_state` to D1; autonomy remains default-off.
- Cron now runs only once daily at 00:05 UTC to recover after the internal daily cap reset. It is not the ordinary activation mechanism.
- Increased internal daily attempt cap from 4 to 100 short attempts. This is provisional and must be checked against actual Neurons consumption.
- Cloudflare Queues Free includes 10,000 operations/day and 24-hour retention; 100 cycles/day are estimated at roughly 300 Queue operations (send/read/delete).
- Workers AI Free includes 10,000 Neurons/day. GLM-4.7-Flash pricing indicates an estimated margin for 100 bounded cycles, but actual usage is not measured and must be verified before raising the cap.

## Implemented boundaries
- One cycle selects an existing task, calls Workers AI with strict JSON schema, validates the selected task ID and status, and writes result and memory.
- When exactly one eligible task remains and it is marked done, the model may propose one bounded Project 3 follow-up task. The Worker validates its title, description, priority and status condition, then inserts it atomically with the cycle result.
- A successful cycle queues its successor. A provider quota/billing error causes durable `QUOTA_STOP`; no paid fallback.
- Blocked or invalid cycles pause the chain; the daily Cron only recovers a chain that stopped specifically at the internal daily cap.
- No browser, arbitrary code execution, shell, GitHub write, trading, payment, messaging, or external side effect.
- If no valid follow-up task is proposed, the chain stops.

## Verification
- Previous v0.1 CI had 12 passing tests and TypeScript check.
- First v0.2 Queue CI run `51399318423`: 15 tests passed, TypeScript check failed because the test called the queue handler with one extra argument. The invocation was corrected.
- Intermediate CI run `51400045571`: test suite exposed a prompt-size assertion that still used the old limit; the test threshold was corrected to reflect the new self-planning instructions.
- Latest CI run `51400404135` passed: all 16 tests, official Cloudflare TypeScript check, and Wrangler configuration/bundle dry-run succeeded.
- Wrangler dry-run validated the Worker bundle, Queue producer/consumer configuration, DLQ, daily recovery Cron, D1 binding placeholder, and Workers AI binding without deploying or creating resources.
- Queue-driven tests cover ten chained cycles, generated follow-up tasks, memory carry-forward, queue-send retry without repeated inference, daily-cap recovery, provider quota stop, default-off behavior, authenticated start, duplicate-start rejection and pause.
- The integration tests use a deterministic fake D1 and mocked Queue/AI; they do not prove live Cloudflare behavior.

## Not verified
- Live Queue/D1 creation.
- Actual Workers AI model entitlement, Neurons use, and 0-cost behavior on the user's account.
- Ten consecutive real cloud cycles.
- Execution of real project work beyond bounded reasoning and follow-up task planning.

## Hard stop
Do not deploy until the Cloudflare account is confirmed to be Workers Free and model entitlement/billing behavior are verified. No passwords, API tokens, recovery codes, or payment details should be sent in chat.
