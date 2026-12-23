# Project 3 — implementation status

Last updated: 2026-12-23

## Repository isolation

- Work is on `project-3-cloud-autonomy`.
- The repository's `main` branch and root `EVA_CONTEXT.md` have not been changed.
- The Windows EVA automation is untouched.
- No Cloudflare account, database, Worker, secret, token, or payment setting has been created or modified.

## Implemented in branch v0.1

- Cloudflare Worker scheduled entry point, proposed every six hours.
- D1 schema for runtime state, tasks, cycles, durable memory, and event log.
- Unique trigger key for duplicate-cycle rejection.
- Explicit default-off deployment switch: `AUTONOMY_ENABLED=false`.
- Runtime state must also be `READY` before model calls.
- Internal model-call cap defaults to four per UTC day; the fifth attempt is skipped without calling the model. The cap resets on the next UTC day.
- Provider quota/billing/paid-plan errors set durable `QUOTA_STOP`; no automatic paid fallback exists.
- Workers AI request asks for a strict JSON schema. The response normalizer accepts the structured `response` object as well as text.
- Model decisions must refer to an existing task, use an allowed task state, contain bounded non-empty text, and contain no unexpected properties.
- Worker exposes only a read-only `/health` route; no shell, arbitrary code execution, GitHub writes, trading, payment, messaging, or other external action is implemented.
- Starter tasks are seeded by the D1 schema.

## Verification completed

- SQLite schema smoke test passed: schema created, three starter tasks seeded, duplicate trigger insert ignored, model-call counter incremented, memory row persisted, and task status updated.
- GitHub Actions TypeScript check passed using the pinned published `@cloudflare/workers-types@5.20261217.1` package.
- Local runtime checks passed: 13 assertions covering the default-off switch, quota classifier, Workers AI JSON envelope, strict decision validation, and prompt bounds.
- GitHub Actions run `51397809489` passed after switching CI to npm 11.21.2: 9 engine tests and TypeScript check passed.
- GitHub Actions run `51398221361` passed: 12 tests total (9 engine tests + 3 Worker integration simulations) and TypeScript check passed.
- GitHub Actions run `51398335691` also passed after the status update: dependency install, all 12 tests, and TypeScript check succeeded.
- Worker integration simulation verified ten completed cycles over three simulated UTC days, durable memory carry-forward, duplicate-trigger rejection, daily-cap reset, default-off behavior, and persistent provider-quota stop.
- The Worker integration tests use a deterministic fake D1 database and mocked AI binding. They verify application logic, not the live Cloudflare runtime or actual D1 implementation.
- Official Cloudflare model documentation confirms the selected model ID and JSON Schema response mode. This does not confirm the user's account entitlement or free-plan billing behavior.

## CI issue and correction

- First GitHub Actions run: `51397672366`.
- Checkout and Node setup passed. Dependency installation failed before tests/typecheck started.
- Runner used Node 22.24.0 with npm 10.9.9. The error was npm Arborist's `Cannot read properties of null (reading 'edgesOut')`, a known npm 10 peer-resolution defect (npm/cli issue #9787), not a reported TypeScript or project test failure.
- CI workflow was updated to install npm 11.21.2 before dependencies. The follow-up run has not yet been confirmed.

## Not yet verified

- Wrangler validation against the live Cloudflare platform.
- D1 migration on a real account.
- Workers AI free-plan entitlement and real neuron consumption.
- Cron reliability and ten consecutive real cloud cycles.
- Automatic autonomous task execution beyond planning, selecting an existing task, recording a bounded result, and preserving memory. There is deliberately no browser, repository write, or arbitrary tool execution yet.

## Hard stop / user-dependent gate

Do not deploy or create Cloudflare resources until the account's actual plan and billing protections are confirmed. If the account is not clearly on Workers Free with Workers AI free allocation and D1 Free, stop. The internal call cap is an additional guard, not a guarantee of zero cost on a paid account.

The only account-side fact eventually needed from the user is whether a Cloudflare account exists and whether it is on the Free plan. No password, API token, recovery code, or payment information should be sent in chat.
