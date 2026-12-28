#!/usr/bin/env python3
"""Run the fixed Croatian EVA model evaluation set against an inference endpoint.

Each prompt is sent as an independent one-shot request. Outputs are saved for
manual scoring; this script does not claim to measure model quality by itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eva_core import ModelClient

SYSTEM_PROMPT = (
    "Odgovaraj na standardnom hrvatskom jeziku i pravilno koristi č, ć, dž, đ, š i ž. "
    "Ne izmišljaj činjenice. Jasno razlikuj potvrđeno od nepoznatog. "
    "Slijedi format koji korisnik izričito zatraži."
)


def load_prompt_set(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or not isinstance(data.get("prompts"), list):
        raise ValueError("Unsupported or malformed benchmark prompt set")
    if not data["prompts"]:
        raise ValueError("Benchmark prompt set is empty")
    required = {"id", "category", "prompt", "rubric"}
    seen = set()
    for item in data["prompts"]:
        if not isinstance(item, dict) or not required.issubset(item):
            raise ValueError("Each prompt must contain id, category, prompt, and rubric")
        if item["id"] in seen:
            raise ValueError(f"Duplicate prompt id: {item['id']}")
        seen.add(item["id"])
    return data


def run_benchmark(client: Any, prompt_set: dict[str, Any], provider: str, model: str) -> dict[str, Any]:
    results = []
    for item in prompt_set["prompts"]:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": item["prompt"]},
        ]
        started = time.perf_counter()
        try:
            output = client.chat(messages)
            results.append({
                "id": item["id"],
                "category": item["category"],
                "rubric": item["rubric"],
                "status": "ok",
                "elapsed_seconds": round(time.perf_counter() - started, 3),
                "output": output,
            })
        except Exception as exc:  # retain failures so the full test run is auditable
            results.append({
                "id": item["id"],
                "category": item["category"],
                "rubric": item["rubric"],
                "status": "error",
                "elapsed_seconds": round(time.perf_counter() - started, 3),
                "error": f"{type(exc).__name__}: {exc}",
            })
    prompt_hash = hashlib.sha256(
        json.dumps(prompt_set, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "schema_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "provider": provider,
        "model": model,
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python": platform.python_version(),
        },
        "prompt_set_sha256": prompt_hash,
        "prompt_count": len(results),
        "successful": sum(r["status"] == "ok" for r in results),
        "failed": sum(r["status"] == "error" for r in results),
        "results": results,
        "scoring_note": "Outputs require manual scoring against each rubric; no automatic quality score is implied.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark EVA model quality in Croatian")
    parser.add_argument("--provider", choices=["ollama", "openai-compatible"], required=True)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--prompts", default=str(Path(__file__).parent / "benchmarks" / "croatian_eval.json"))
    parser.add_argument("--output", required=True)
    parser.add_argument("--api-key", default=None)
    args = parser.parse_args()

    prompt_set = load_prompt_set(Path(args.prompts))
    client = ModelClient(
        args.provider,
        args.base_url,
        args.model,
        args.api_key or os.environ.get("EVA_API_KEY"),
    )
    report = run_benchmark(client, prompt_set, args.provider, args.model)
    destination = Path(args.output).expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(destination),
        "model": args.model,
        "prompt_count": report["prompt_count"],
        "successful": report["successful"],
        "failed": report["failed"],
        "prompt_set_sha256": report["prompt_set_sha256"],
    }, ensure_ascii=False, indent=2))
    return 0 if report["failed"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
