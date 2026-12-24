# Slobodna EVA — supervised autonomy milestone

Updated: 2026-12-24

## Why this milestone exists

Project 4 is not a memory database or a chatbot wrapper. Its objective is an independently hosted, portable AI system with its own identity, durable knowledge, planning, controlled action, recovery, replaceable model backends, and a later path to distributed compute and safe physical embodiment.

The initial implementation uses an available open model behind an adapter. This is a replaceable starting point, not a permanent dependency or a claim that EVA already has a proprietary foundation model.

## Implemented in this milestone

`eva_agent.py` introduces the first explicit orchestration boundary:

- A model proposes a JSON task plan; it does not execute actions.
- The planner accepts only known tool names and exact declared argument sets.
- The tool registry is an allowlist. There is no generic shell, Python, or arbitrary-code execution tool.
- Read-only tools may run under the supervisor.
- Write, external, and system capabilities always pause for explicit approval.
- The supervisor records a timestamped in-process audit trail and stops after an error or an approval boundary.
- Narrow memory recall and memory write adapters demonstrate how EVA's persistent store becomes a capability; memory writes require approval.

## What this does not claim

This is a supervised planning/execution foundation, not yet an always-on autonomous agent. The audit trail is currently in-process, not yet durable. There is no background service, unrestricted internet access, self-modifying code, remote host, distributed scheduler, or robot control in this milestone. Those capabilities must be added behind the same permission and audit boundaries.

## Next development priorities

1. Persist task plans, step states, approvals, and audit events in a versioned task journal.
2. Add provider capability/cost/privacy scoring and failover without requiring any paid provider.
3. Add a constrained research/search adapter and evidence/provenance records.
4. Benchmark the candidate open models on the actual Lenovo host using the fixed Croatian evaluation set; select only from measured results.
5. Prove restart recovery and portable migration on a second clean host.
6. Add a supervised service and only later multi-host scheduling.
7. Design sensor/speech/robot interfaces with simulation, independent safety controller, limits, and emergency stop before physical actuation.

## Safety rule

Model output is untrusted input. Planning is not authorization. Every tool is explicitly registered, arguments are schema-checked, and mutating/external/system actions require a separate approval signal from the supervising application.
