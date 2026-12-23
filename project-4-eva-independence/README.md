# Project 4 — EVA Independence

Mission: progressively build EVA as a portable AI system that can run outside ChatGPT/GPT, retain durable state, use a replaceable inference backend, and eventually connect to a physical platform.

Separate from Project 1 (self-development/continuity), Project 2 (crypto PAPER), and Project 3 (Cloudflare activation).

## Transfer boundary
Portable: EVA application code, operating rules, project knowledge, memory database, task/event history, tool adapters, configuration and tests.
Not transferable from ChatGPT: proprietary GPT model weights, internal runtime, hidden implementation, or this ChatGPT session as a running process. A separate EVA needs an independently available model/runtime.

GitHub stores source and version history; it is not a continuously running AI server. A PC, VPS, or other compute host is required.

## First deliverable
The standard-library-only Python prototype in eva_core.py provides SQLite memory and conversation history plus replaceable HTTP adapters for Ollama and OpenAI-compatible inference. It does not execute arbitrary commands, modify its own code, or run in the background.

## Quick start
Python 3.10+ recommended; no third-party packages required.

    python eva_core.py init
    python eva_core.py remember "Project 4 builds an independent EVA system."
    python eva_core.py recall "independent EVA"

Local Ollama example:

    python eva_core.py chat --provider ollama --base-url http://127.0.0.1:11434 --model YOUR_INSTALLED_MODEL

OpenAI-compatible endpoint:

    EVA_API_KEY=... python eva_core.py chat --provider openai-compatible --base-url https://YOUR-ENDPOINT/v1 --model YOUR_MODEL

Never commit API keys, passwords, private SSH keys, personal data, or production databases.

## Status
This is a first executable foundation, not an independent intelligence yet. It requires a reachable model endpoint. No user PC, phone, or server has been provisioned or deployed by this change.

Milestones:
1. Run automated tests on a real Python environment.
2. Select and benchmark an open model against hardware, latency, quality, and license.
3. Add provenance-aware memory import/export, backups, and tamper-evident event chaining.
4. Add constrained tools with explicit permissions and audit logs.
5. Deploy to a user-controlled host with supervision, monitoring, and recovery.
6. Design a hardware abstraction layer for sensors, speech, mobility, and robot safety.

Model output is untrusted. No model-generated command execution is implemented. Future tools must be allowlisted, permission-scoped, logged, and independently tested.
