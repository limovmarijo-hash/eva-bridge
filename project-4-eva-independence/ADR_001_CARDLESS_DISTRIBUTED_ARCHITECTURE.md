# ADR-001 — Cardless, portable deployment for Slobodna Eva

Date: 2026-12-24
Status: Accepted as the current engineering direction; deployment details remain subject to testing.

## Decision

Slobodna Eva will be designed as a distributed, provider-neutral system. The Lenovo 81V5 laptop is the first local execution host for the EVA core. The core must not depend on a particular cloud provider, database vendor, model vendor, or physical computer.

The user explicitly does not want to provide a bank card or bank-account details to obtain infrastructure. Therefore Oracle Cloud and any other service requiring a payment card are excluded from the initial deployment path.

## Target topology

- **Local Lenovo host:** runs the portable EVA orchestration core, task scheduler, permission checks, provider adapters, and a local cache/working database. It runs only while the laptop is powered on and connected.
- **External durable memory:** accessed through a replaceable MemoryBackend interface. The first cardless-compatible implementation may use a private GitHub repository as an encrypted, versioned backup and synchronization store, not as a live SQL database. The local database remains the transactional working cache until a true remote database is selected and verified.
- **Source and release history:** GitHub source repository, with Project 4 kept isolated on its own branch until reviewed. Never put API keys, passwords, private conversation data, or plaintext personal memory in a public repository.
- **AI inference providers:** a local model endpoint where hardware permits, plus optional remote providers through explicit adapters. ChatGPT/OpenAI is an external provider, never the identity or control plane of EVA. Provider use is selected per task and subject to availability, privacy policy, and cost limits.
- **Search and specialist tools:** provider adapters for web search (Google where an authorized interface is available), document retrieval, code execution in a sandbox, and future specialist services. No provider is mandatory; fallbacks are supported.
- **Future compute migration:** the same core and data formats must run on another Windows/Linux host or server without rewriting the memory schema or identity configuration.

## Hardware constraints

The current Lenovo 81V5 has an AMD Ryzen 5 3500U, integrated Radeon Vega 8, and approximately 8 GB installed RAM according to the two reported 4 GB modules. The Windows-reported usable physical memory was about 5.71 GiB. This is a constrained development host, not a suitable target for large local models or heavy concurrent workloads.

Consequences:
- Keep the core lightweight.
- Do not require a local large language model for core operation.
- Treat a small local model as optional and benchmark it before adoption.
- Offload heavier inference and compute to optional external providers.
- The laptop must remain on for local orchestration; this is not continuous cloud hosting.

## Memory design and safeguards

Memory must be portable and backend-independent. Define an interface for append, query, export, import, integrity verification, and synchronization. Preserve event timestamps in UTC, source/provenance, project association, and links between questions, answers, decisions, reasons, results, and open tasks.

For the initial cardless phase:
1. Keep a local transactional SQLite working store on the Lenovo.
2. Add encrypted, versioned snapshots and append-only event exports to a private GitHub repository, using a credential stored only on the Lenovo (never in source code).
3. Verify exports by hashes and test restore into a clean database.
4. Do not treat GitHub as a low-latency database or expose memory in the public source repository.
5. Before enabling automatic sync, define conflict handling, retention, encryption-key recovery, and a backup independent of GitHub.

A later remote database can replace or supplement this backend only after its no-card signup conditions, privacy, durability, exportability, and free-tier limits have been checked.

## Provider selection policy

For every task, EVA should:
1. Estimate whether its own local model/tools are sufficient.
2. Select the least-cost suitable provider or tool.
3. Check provider availability and expected cost before paid calls.
4. Send only the minimum necessary data.
5. Verify important claims using independent evidence where possible.
6. Record provider, model/tool version, timestamp, inputs/outputs or safe references, confidence, and verification outcome.
7. Fall back to another provider or state the limitation when unavailable.

No API key or secret may be requested in chat or committed to Git. Credentials belong in local environment variables or an OS credential store. External calls must have timeouts, rate limits, cost ceilings, and auditable logs.

## Autonomy and safety boundary

EVA may autonomously plan and execute low-risk, reversible tasks within an explicit allowlist. It must ask for human approval before spending money, changing account/security settings, publishing private data, deleting data, sending messages as the user, running arbitrary shell commands, or controlling physical actuators.

Model output is untrusted input. Never execute model-generated shell commands directly. Tool adapters validate structured arguments and permissions. Physical embodiment later requires simulation, hard motion limits, emergency stop, and an independent safety controller.

## Acceptance tests

- Core starts on the Lenovo without ChatGPT or any remote model configured.
- Memory export is encrypted, hash-verified, and restorable on a clean host.
- Switching or disabling an inference provider does not alter identity or memory.
- A search provider outage triggers a fallback or a clear limitation, not fabricated results.
- API cost ceilings and timeouts are enforced.
- The system recovers after process restart without losing committed events.
- The same data export imports on a second machine.
- No credentials or private memory are present in public Git history.

## Explicit non-claims

This decision document is an architecture decision, not proof of deployment. No remote memory service, local model, Google search API, or autonomous always-on service is claimed as configured until it is implemented and tested. A laptop cannot continue running while powered off. GitHub stores code and versioned files; it does not host a continuously running EVA process.
