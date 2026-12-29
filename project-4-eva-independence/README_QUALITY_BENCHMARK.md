# EVA Croatian quality benchmark

Run from PowerShell after synchronizing this Project 4 branch to the Lenovo:

```powershell
Set-Location "$HOME\EVA-Automation\Project4-SlobodnaEva"
Set-ExecutionPolicy -Scope Process Bypass -Force
.\Run-EVA-Quality-Benchmark.ps1
```

The runner:
- uses the fixed 15-prompt `benchmarks/croatian_eval_v2.json` set;
- uses the same Croatian system constitution as the desktop chat;
- tests only models already present in the local Ollama catalogue;
- never downloads, installs, replaces, or removes a model;
- refuses to run when another Ollama model is already loaded;
- checks free physical RAM before starting;
- runs models sequentially and stops only the model it just benchmarked;
- saves raw output and latency reports under `benchmark-results\`.

Default comparison order:
1. `qwen2.5:0.5b` — existing baseline;
2. `qwen2.5:1.5b` — candidate, only if already installed;
3. `qwen3:1.7b` — candidate, only if already installed.

Missing candidates are skipped, not pulled. A model's package size is not its peak runtime RAM use. Do not install a candidate until there is adequate free disk space and the user explicitly authorizes that download.

Each report includes the exact prompt-set hash, raw model outputs, per-prompt latency, model identifier, and host metadata. The script does not assign an automatic language-quality score. Review the outputs against the rubric in the JSON file, ideally without looking at the model name first.

This is a one-shot quality benchmark. It does not prove cross-session memory continuity. That requires a separate multi-turn test and independent inspection of the resulting memory records.
