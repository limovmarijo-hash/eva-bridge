import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmark_model import load_prompt_set, run_benchmark, SYSTEM_PROMPT


class FakeClient:
    def __init__(self):
        self.calls = []

    def chat(self, messages):
        self.calls.append(messages)
        return "Odgovor na hrvatskom."


class BenchmarkTests(unittest.TestCase):
    def test_benchmark_uses_same_croatian_eva_constitution(self):
        self.assertIn("Ti si EVA, lokalni AI asistent", SYSTEM_PROMPT)
        self.assertIn("standardnim hrvatskim jezikom", SYSTEM_PROMPT)
        self.assertNotIn("You are EVA", SYSTEM_PROMPT)

    def test_load_prompt_set_and_run_independent_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompt_file = Path(tmp) / "prompts.json"
            prompt_file.write_text(
                '{"schema_version":1,"prompts":['
                '{"id":"a","category":"language","prompt":"Bok","rubric":"Pozdrav"},'
                '{"id":"b","category":"reasoning","prompt":"Zašto?","rubric":"Obrazloženje"}]}',
                encoding="utf-8",
            )
            prompt_set = load_prompt_set(prompt_file)
            client = FakeClient()
            report = run_benchmark(client, prompt_set, "ollama", "test-model")

        self.assertEqual(len(client.calls), 2)
        self.assertEqual(client.calls[0][1]["content"], "Bok")
        self.assertEqual(client.calls[1][1]["content"], "Zašto?")
        self.assertEqual(report["successful"], 2)
        self.assertEqual(report["failed"], 0)
        self.assertNotEqual(report["results"][0]["id"], report["results"][1]["id"])
        self.assertTrue(report["prompt_set_sha256"])


if __name__ == "__main__":
    unittest.main()
