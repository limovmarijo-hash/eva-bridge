# Registar komponenti — istraživačka procjena

**Pregled izvora:** 23.12.2026. Informacije o verzijama i licencama mogu se promijeniti; ponovno provjeriti prije instalacije. Ovo je selekcija kandidata, ne potvrda da su testirani.

| Sloj | Kandidat | Službeni izvor | Licenca / status | Procjena |
|---|---|---|---|---|
| Workflow/orchestration | LangGraph | https://github.com/langchain-ai/langgraph | MIT prema LICENSE | Prvi kandidat za kontrolirani graph, checkpoint i durable execution. Ne mora upravljati cijelom aplikacijom. |
| Stateful agent runtime | Letta Code | https://github.com/letta-ai/letta-code | Provjeriti točan LICENSE i uvjete trenutnog izdanja prije odabira | Važno: Letta README upućuje na letta-code kao aktualni izvor; stari Letta V1 API je arhiviran. Ne graditi na zastarjelom V1. |
| Agent platform | Agno | https://github.com/agno-agi/agno | Apache-2.0 prema README | Široka platforma: agenti, workflow, memory, scheduling, durable queue, human approval i AgentOS. Potencijalno preširoko za mali prvi prototip; istražiti stvarne ovisnosti i free/self-host zahtjeve. |
| Lightweight agent library | smolagents | https://github.com/huggingface/smolagents | Apache-2.0 prema GitHub | Dobar kandidat za eksperimente; code agent zahtijeva pravi sandbox. Njegov LocalPythonExecutor nije sigurnosna granica. |
| Model serving | Ollama | https://github.com/ollama/ollama | MIT | Jednostavan lokalni model server; benchmarkirati ARM64 i memoriju. |
| Model inference | llama.cpp | https://github.com/ggml-org/llama.cpp | MIT | Kandidat za GGUF/CPU inference; benchmarkirati ARM64. |
| Tool protocol | MCP Python SDK | https://github.com/modelcontextprotocol/python-sdk | MIT | Standardno sučelje za alate/resurse/prompts. Ne izlagati HTTP transport javno bez authn/authz. |
| Memory | Mem0 | https://github.com/mem0ai/mem0 | Provjeriti aktualnu LICENSE i komponente | Kandidat za memory layer; ne uvoditi prije retrieval evaluacije. |
| Durable state | SQLite | https://www.sqlite.org/ | Public domain | Osnovna transakcijska baza za prototip, queue, events i checkpoint index. |
| Coding sandbox | Docker/Podman | https://github.com/moby/moby ; https://github.com/containers/podman | Provjeriti licencu i runtime | Izolirati kod od hosta; rootless gdje je moguće, bez docker.sock mounta. |

## Važne ispravke i opažanja
- Letta aktivni README navodi da se trenutačni izvor nalazi u `letta-ai/letta-code`; stari V1 API je na archive grani.
- Agno README sada opisuje AgentOS kao runtime s schedulingom, durable execution/queue, human approval, tracing i memory. Vrijedi usporediti s LangGraphom, a ne unaprijed odbaciti.
- smolagents izričito upozorava da LocalPythonExecutor nije sigurnosni sandbox. Generirani kod mora ići u stvarno izolirano okruženje.
- MCP je protokol za povezivanje, ne zamjena za autorizaciju, sandbox ili task engine.
- Nemojmo instalirati sve frameworke. Napraviti mali proof-of-concept i usporediti operativnu složenost, RAM, licence, checkpoint ponašanje i oporavak.

## Predloženi shortlist za prototip
1. Vlastiti mali durable task ledger u SQLite.
2. LangGraph kao opcionalni workflow orchestrator, usporediti s Agno AgentOS.
3. Jedan model adapter; Ollama ili llama.cpp samo ako resursi dozvoljavaju.
4. MCP alatni adapter, isprva samo read-only.
5. smolagents/Letta istraživački branch, ne produkcijski dependency dok se ne dokaže potreba.

## Izvori pregledani
- LangGraph README i LICENSE: https://github.com/langchain-ai/langgraph ; https://github.com/langchain-ai/langgraph/blob/main/LICENSE
- LangGraph persistence docs: https://docs.langchain.com/oss/python/langgraph/persistence
- Letta README: https://github.com/letta-ai/letta
- Agno README: https://github.com/agno-agi/agno
- smolagents README: https://github.com/huggingface/smolagents
- Ollama LICENSE: https://github.com/ollama/ollama/blob/main/LICENSE
- llama.cpp README: https://github.com/ggml-org/llama.cpp
- MCP Python SDK README/LICENSE: https://github.com/modelcontextprotocol/python-sdk
- Mem0: https://github.com/mem0ai/mem0
