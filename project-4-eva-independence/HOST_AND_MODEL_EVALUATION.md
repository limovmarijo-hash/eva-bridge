# Project 4 — host and model evaluation (2026-12-24)

## Working name and mission
Working name accepted in the prior Project 4 discussion: **Slobodna Eva**.
Build a portable EVA system that can run on infrastructure outside ChatGPT, with its own model runtime, application logic, memory, project registry, task orchestration, and later a safe embodiment interface.

## Current evidence
- The portable Python core, SQLite memory, event history, Ollama/OpenAI-compatible adapters, and JSON migration are in the isolated Project 4 branch.
- CI run 51549095841 (run #17, commit d85db17b531d5340fce8f71ecaabed0ac6a0c08d) completed successfully on Python 3.10, 3.11, 3.12, and 3.13 after adding cross-checks between event records and memory/message tables.
- This is prototype validation only. No cloud host has been provisioned and no local model has been benchmarked.

## Free-first host candidate: Oracle Cloud Always Free
Oracle's current Always Free documentation lists OCI Ampere A1 Arm compute with up to 1,500 OCPU-hours and 9,000 GB-hours per month, equivalent to 2 OCPUs and 12 GB RAM for an Always Free tenancy. It also lists 200 GB of Always Free block-volume storage. These resources must be provisioned in the tenancy's home region. Oracle warns that an "out of host capacity" message can prevent provisioning temporarily.

Official references:
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- https://www.oracle.com/cloud/free/

Assessment:
- Good first target for hosting EVA's API/core, SQLite memory, project registry, monitoring, and a small quantized CPU model.
- 2 OCPUs are modest; do not promise fast inference or production-grade throughput.
- Availability is not guaranteed in every region at the time of creation.
- Use only Always Free-labelled resources and configure budget/cost alerts before provisioning. Do not upgrade to Pay As You Go without explicit user approval.
- A serverless GitHub repository is not a substitute for this runtime host.

## Initial model candidates (not a final selection)
All three are open-weight Qwen3 models with Apache 2.0 licensing according to the linked model/vendor pages. Qwen reports support for 100+ languages and dialects, but that is not proof of strong Croatian reasoning; Croatian must be evaluated directly.

| Candidate | Published quantized size | Intended role |
|---|---:|---|
| Qwen3 0.6B Q4_K_M | about 523 MB | Lightweight fallback / endpoint smoke test |
| Qwen3 1.7B Q4_K_M | about 1.4 GB | Primary first pilot candidate |
| Qwen3 4B Q4_K_M | about 2.5 GB | Higher-quality comparison if memory and latency permit |

References:
- https://ollama.com/library/qwen3/tags
- https://ollama.com/library/qwen3:1.7b
- https://ollama.com/library/qwen3:4b
- https://huggingface.co/Qwen/Qwen3-1.7B-GGUF
- https://huggingface.co/Qwen/Qwen3-0.6B
- https://qwenlm.github.io/blog/qwen3/

The model file size is not the same as total runtime RAM. KV cache, context length, runtime overhead, OS, and concurrent services consume additional memory. Actual latency on Ampere A1 must be measured.

## Runtime
Ollama publishes an ARM64-specific Linux installation package and documents running it as a systemd service:
- https://docs.ollama.com/linux

The current EVA core already speaks the Ollama HTTP chat API, so this is the shortest integration path for the first pilot. A later phase should test llama.cpp as a second backend to avoid coupling deployment to one model server.

## Croatian model acceptance benchmark
Do not select a model by parameter count or marketing claims. On the target host, run the same fixed test set against each candidate and record:
1. Croatian grammar and correct diacritics (č, ć, dž, đ, š, ž).
2. Faithful summarization of EVA project records without invented facts.
3. Retrieval-grounded answers with explicit uncertainty when memory lacks an answer.
4. Multi-step planning and ability to distinguish Projects 1–4.
5. Tool-call planning without executing unapproved actions.
6. Stability: no loops, truncation, malformed responses, or session mixing.
7. First-token latency, total response time, tokens/second if available, peak RAM, and CPU load.

Minimum acceptance:
- Zero fabricated claims in the fixed factual-memory test.
- Correct project separation in all project-identity questions.
- Correct Croatian diacritics in the majority of tested responses; any persistent corruption is a failure.
- Memory correctness is tested separately from model fluency.
- Keep raw prompts, outputs, model tag/hash, runtime version, and machine metrics so results are reproducible.

## Deployment sequence
1. User creates or confirms access to an Oracle Cloud account and its home region; no credentials are stored in GitHub.
2. Check that the selected Ampere A1 shape is marked Always Free before creation.
3. Provision Ubuntu ARM64 using only 2 OCPUs / 12 GB RAM and a conservative boot volume.
4. Install Ollama's ARM64 runtime; verify service and API health.
5. Pull Qwen3 1.7B Q4_K_M first; record model digest.
6. Run the Croatian benchmark, then compare 0.6B and 4B if useful.
7. Deploy EVA core as a separate least-privilege service, with persistent data directory, encrypted backups, logs, restart policy, and firewall restrictions.
8. Prove operation with ChatGPT disconnected: cold start, conversation, persistent memory, process restart, export/import, and recovery.
9. Only after these gates pass, add permissioned tools and supervised autonomous task execution.

## Explicit non-claims
- No Oracle account, cloud instance, SSH connection, or server has been created by this work.
- No model has been downloaded or run on the target hardware.
- Qwen3 1.7B is a provisional pilot candidate, not a proven best model for Croatian.
- Passing GitHub CI does not prove model quality, server availability, autonomy, or consciousness.
