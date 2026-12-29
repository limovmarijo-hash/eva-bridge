"""Cross-component contract tests for the GPT response receipt producer and importer."""
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from development_handoff import build_handoff_event
from eva_local_bridge import Relay
from gpt_activation_consumer import ActivationConsumer


class GPTReceiptContractTests(unittest.TestCase):
    def test_consumer_published_response_receipt_is_imported_by_bridge(self):
        event = build_handoff_event({
            "task_id": "receipt-contract-test",
            "objective": "Verify producer/importer receipt compatibility",
            "summary": "Exercise the actual consumer receipt shape against the Bridge importer",
            "status": "completed",
            "completed_steps": 1,
        })
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            relay_path = root / "relay"
            relay_path.mkdir()
            (relay_path / ".git").mkdir()
            activation_script = root / "activate.ps1"
            activation_script.write_text("# isolated test double", encoding="utf-8")

            consumer = ActivationConsumer(
                relay_repo=relay_path,
                state_file=root / "consumer-state.json",
                prompt_file=root / "prompt.txt",
                activation_script=activation_script,
            )
            state = {"schema_version": 1, "events": {}}
            consumer._state = lambda: state
            consumer._refresh = lambda: None
            consumer._receipt_exists = lambda event_id: False
            consumer._event_paths = lambda: [f"events/{event['event_id']}.json"]
            consumer._read_event = lambda path: event
            published = []
            consumer._publish_receipt = published.append

            def fake_activation(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                correlation_id = args[args.index("-CorrelationId") + 1]
                captured_at = dt.datetime.now(dt.timezone.utc).isoformat()
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": correlation_id,
                    "thread_id": "0123456789abcdef0123456789abcdef",
                    "captured_at": captured_at,
                    "response_text": "Cross-component receipt contract passed",
                }), encoding="utf-8")
                return "EVA_GPT_HANDOFF_SUBMITTED\\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

            with patch("gpt_activation_consumer._run", side_effect=fake_activation):
                self.assertEqual(consumer.process_one(), "response_received")

            self.assertEqual(len(published), 1)
            receipt = published[0]
            self.assertEqual(receipt["status"], "response_received")
            self.assertEqual(
                set(receipt),
                {
                    "schema_version", "event_id", "correlation_id", "status",
                    "recorded_at", "response_received_at", "response_sha256",
                    "response_text", "thread_id",
                },
            )

            importer = Relay(relay_path, "origin")
            listing = f"events/{event['event_id']}.json\\nactivations/{event['event_id']}.json"

            def fake_git(repo_path, *args, timeout=90):
                if args[:3] == ("ls-tree", "-r", "--name-only"):
                    return listing
                if args[:1] == ("show",):
                    if args[1] == f"origin/results:activations/{event['event_id']}.json":
                        return json.dumps(receipt)
                    if args[1] == f"origin/results:events/{event['event_id']}.json":
                        return json.dumps(event)
                raise AssertionError(args)

            inbox = root / "gpt-inbox"
            with patch("eva_local_bridge.git", side_effect=fake_git):
                self.assertEqual(importer.import_gpt_responses(inbox), 1)

            imported = json.loads((inbox / f"{event['event_id']}.json").read_text(encoding="utf-8"))
            self.assertEqual(imported, receipt)


if __name__ == "__main__":
    unittest.main()
