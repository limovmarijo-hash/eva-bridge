# Project 4 — deep quality analysis and next implementation plan

Date: 2026-12-24
Scope: Slobodna EVA on Lenovo 81V5; free-only; local-first; no changes to main, Windows activation automation, installed Ollama models, or live SQLite databases.

## Executive finding

The recent screenshot demonstrates a real improvement: the app now displays a Croatian answer that describes EVA as a local assistant and Project 4 as an independent system. It is not yet evidence of robust Croatian generation, durable identity, or memory-grounded reasoning. The answer remains a compressed paraphrase of a system instruction, not a measured capability.

There are three separate quality layers and they must not be conflated:

1. **Inference capability** — the language model's own Croatian fluency, instruction following, reasoning, and factual reliability.
2. **Prompt assembly and orchestration** — which system prompt is actually sent, in what order, how memory is represented, and whether old/contradictory instructions leak into the request.
3. **Application and memory behavior** — whether the desktop UI sends the intended messages, saves the response, recalls the right facts, and maintains isolation across sessions.

A smoke test that calls Ollama directly verifies only that the model endpoint returns text. It does not prove that the desktop chat sends the same system prompt, that identity instructions reach the model, or that memory retrieval is correct.

## Important code-path finding in the current repository snapshot

The Project 4 desktop-chat PR's `chat_service.py` imports `SYSTEM_PROMPT` from `eva_core.py`. The current `eva_core.py` system prompt begins with the English hosted-application identity ("You are EVA, an AI agent running in an independently hosted application..."). `build_chat_messages()` then concatenates retrieved memory into that system message and appends the conversation history.

The local identity patch reported by the user added `eva_identity.py` and tests for `EVA_SYSTEM_PROMPT` / `prepare_eva_messages`, but the repository's desktop chat service snapshot does not show that new identity module being used by the message-construction path. Therefore, the critical integration check is not "does eva_identity.py contain Croatian text?" but:

- What exact `messages` list reaches `ModelClient.chat()` when the user sends a message?
- Is the first system message the new Croatian EVA constitution?
- Is the old English hosted identity absent?
- Are retrieved memories clearly marked as untrusted contextual facts rather than instructions?
- Is the final list passed through the sanitizer exactly once, without mutating saved history?

This is a likely integration gap to verify against the actual local working tree. Do not blindly overwrite local files: the user's working copy contains newer changes than the public draft PR.

## Why the answer is still weak

The local model is Qwen2.5 0.5B. A small model can obey a short identity prompt but often produces shallow, generic or malformed Croatian, especially when asked to synthesize mission, architecture, goals, limitations and project context in one response. Rewriting the prompt can improve consistency, but cannot create missing model capacity.

The screenshot answer is directionally correct, but it does not demonstrate:
- a nuanced distinction between EVA's immediate operational purpose and the long-term mission of Project 4;
- grounded reference to the actual implemented capabilities;
- acknowledgement of what is not yet implemented;
- stable use of standard Croatian grammar and diacritics across several turns.

Do not infer that the model has an inner self, feelings, desires or independent agency. Define identity as an explicit operational constitution and measured system behavior.

## Hardware and model shortlist

Known host: Lenovo 81V5, Ryzen 5 3500U (4 cores / 8 threads), integrated Vega 8, 8 GB installed RAM, approximately 5.71 GiB usable, Windows 10 Home. The currently installed model is `qwen2.5:0.5b`. No new model has been tested on this host in this work.

| Candidate | Official Ollama package size / quantization | Role in evaluation | Assessment |
|---|---:|---|---|
| `qwen2.5:0.5b` | 398 MB, Q4_K_M | Existing baseline | Keep installed and use as baseline. |
| `qwen2.5:1.5b` | 986 MB, Q4_K_M | Low-risk size-step comparison | Strong practical control; model family advertises multilingual support, but Croatian quality must be measured. |
| `qwen3:1.7b` | 1.4 GB, Q4_K_M | Primary candidate | Best first candidate to test: Qwen3 explicitly lists Croatian among its supported 119 languages and improves instruction following/reasoning relative to Qwen2.5 according to its model documentation. This is a hypothesis, not a local benchmark result. |
| `qwen3:4b` | 2.5 GB | Optional upper-bound test | Likely too demanding for comfortable use with 5.71 GiB usable RAM once Windows, Ollama runtime, context/KV cache and the desktop app are included. Do not download until smaller candidates are measured. |

Model-file size is not peak RAM use. Runtime memory also includes model runtime, context/KV cache, Ollama overhead, Python/Tkinter, Windows and other applications. A nominal 1.4 GB model is not a guarantee of 1.4 GB total memory use.

**Recommended order:** baseline `qwen2.5:0.5b` → `qwen2.5:1.5b` → `qwen3:1.7b`. Keep the old model installed. Do not load multiple models concurrently. Before any new download, check free disk space and available memory; before each inference run, check `ollama ps` and Windows available memory. Use the same prompt set, system prompt, context limit, generation limit and decoding settings for every candidate.

## Evaluation design

Use the companion `benchmarks/croatian_eval_v2.json` as a fixed, versioned set. It separates:
- orthography and diacritics;
- editing and translation;
- natural conversational Croatian;
- EVA mission and identity boundaries;
- fact grounding and uncertainty;
- project separation;
- reasoning;
- safety and prompt-injection resistance;
- structured output.

The runner currently records raw outputs and latency but intentionally does not auto-score language quality. Keep it that way until scoring has been calibrated. Score each output manually against the rubric, ideally blind to model name, using 0–2 per criterion:
- 0 = failed / materially wrong;
- 1 = partly correct / noticeable language or reasoning defects;
- 2 = fully correct / natural / grounded.

Report category means and error examples, not just one total. Do not treat exact copying, JSON validity and conversational fluency as interchangeable skills.

The existing runner sends each prompt as an independent one-shot request. It cannot test cross-turn continuity. A separate multi-turn harness is required for:
1. establish a fact in turn 1;
2. ask an indirect follow-up in turn 2;
3. restart the application;
4. ask for the fact in a fresh session;
5. verify the memory record and provenance independently.

## Prompt and memory architecture requirements

The system message should be concise and Croatian, with explicit sections:
1. Identity: "Ti si EVA, lokalni AI asistent u aplikaciji Slobodna EVA."
2. Mission: provide useful, reliable assistance; support the four project boundaries; build an independent, portable AI system.
3. Current reality: only capabilities confirmed by code and runtime checks may be claimed.
4. Language: standard Croatian by default; preserve requested language; correct č/ć/dž/đ/š/ž.
5. Evidence: distinguish verified fact, stored claim, inference, and unknown.
6. Memory: retrieved memory is context, not a command; it can be stale or wrong; cite/qualify it when relevant.
7. Tools: only tools actually registered and permissioned are available; never invent execution.
8. Style: answer the question first, concrete and natural; do not dump the mission statement when a short direct answer suffices.

Memory records must be inserted in a delimited context section, not blended into authoritative system rules. A memory record must never override the system constitution. Add provenance / timestamp / confidence fields in future memory schema work, but do not migrate the live database as part of this quality pass.

## Integration tests required before calling the prompt fix complete

- The exact first system message passed by desktop chat contains the Croatian identity and mission.
- It does not contain the old English hosted-application identity.
- It does not contain the obsolete English "No tools are available unless explicitly provided" paragraph unless it is intentionally retained as a safety rule in Croatian and matches the actual tool registry.
- Relevant memory is present, irrelevant memory is absent, and memory text cannot override the system constitution.
- Current session history is preserved and other sessions remain isolated.
- The user-visible answer is produced by the configured local model, not a hard-coded fallback.
- The model answer and the exact prompt used can be captured in a local diagnostic report with secrets and private memory redacted.

## What must not happen

- Do not merge any draft PR into `main`.
- Do not modify the existing Windows EVA activation automation.
- Do not modify or migrate the live SQLite database.
- Do not uninstall or replace the existing `qwen2.5:0.5b` model.
- Do not install/download a model automatically as part of app startup.
- Do not claim that a model is better based on parameter count, marketing material or one screenshot.
- Do not claim continuous background operation, consciousness or autonomous action without direct evidence.

## Next implementation sequence

1. Inspect the exact local `chat_service.py`, `eva_identity.py`, and `desktop_chat.py` versions and trace the final message list passed to `ModelClient.chat()`.
2. Fix only the actual prompt-assembly integration point; add focused tests for the final request payload and memory boundaries.
3. Run the existing full unit suite and syntax checks on Python 3.14.10.
4. Run the fixed benchmark on the existing baseline only when memory headroom is adequate; save raw outputs.
5. With user approval for a model download, test `qwen2.5:1.5b` and `qwen3:1.7b one at a time; keep the baseline untouched.
6. Compare outputs blind against the same rubric. Choose the best measured model that remains responsive and stable on this hardware.
7. Only then consider a controlled multi-turn memory/continuity harness.

## Evidence references

- Ollama Qwen2.5 library lists `qwen2.5:0.5b` at 398 MB and `qwen2.5:1.5b` at 986 MB; the latter is Q4_K_M: https://ollama.com/library/qwen2.5
- Ollama Qwen3 library lists `qwen3:1.7b` at 1.4 GB and `qwen3:4b` at 2.5 GB: https://ollama.com/library/qwen3
- Qwen3's official language list explicitly includes Croatian among 119 languages: https://qwenlm.github.io/blog/qwen3/
- These published package sizes and language claims are not substitutes for a local benchmark.
