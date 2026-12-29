"""Exercise the real GPT receipt producer, Git relay publication, and Bridge importer."""
import datetime as dt
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from development_handoff import build_handoff_event
from eva_local_bridge import Relay
from gpt_activation_consumer import ActivationConsumer


def git(*args: str) -> str:
    completed = subprocess.run(
        ["git", *args], text=True, encoding="utf-8", errors="replace",
        capture_output=True, check=False,
    )
    if completed.returncode:
        raise AssertionError(
            f"git command failed ({completed.returncode}): {args!r}: {completed.stderr}"
        )
    return completed.stdout.strip()


class GPTReceiptContractTests(unittest.TestCase):
    def test_real_consumer_publication_is_imported_from_git_relay(self):
        event = build_handoff_event({
            "task_id": "real-receipt-relay-contract-test",
            "objective": "Verify real producer publication and Bridge receipt import",
            "summary": "Use a temporary bare Git relay with a stubbed UI launcher only",
            "status": "completed",
            "completed_steps": 1,
        })
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bare = root / "origin.git"
            relay_path = root / "relay"
            git("init", "--bare", str(bare))
            git("clone", str(bare), str(relay_path))
            git("-C", str(relay_path), "config", "user.name", "EVA test")
            git("-C", str(relay_path), "config", "user.email", "eva-test@example.invalid")
            git("-C", str(relay_path), "checkout", "--orphan", "results")

            event_path = relay_path / "events" / f"{event['event_id']}.json"
            event_path.parent.mkdir(parents=True)
            event_path.write_text(
                json.dumps(event, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            git("-C", str(relay_path), "add", "--", f"events/{event['event_id']}.json")
            git("-C", str(relay_path), "commit", "-m", "Seed synthetic EVA event")
            git("-C", str(relay_path), "push", "--set-upstream", "origin", "results")

            activation_script = root / "activate.ps1"
            activation_script.write_text("# isolated test double", encoding="utf-8")
            consumer = ActivationConsumer(
                relay_repo=relay_path,
                state_file=root / "consumer-state.json",
                prompt_file=root / "prompt.txt",
                activation_script=activation_script,
            )

            def fake_activation(args, timeout=60):
                response_path = Path(args[args.index("-ResponseFile") + 1])
                correlation_id = args[args.index("-CorrelationId") + 1]
                captured_at = dt.datetime.now(dt.timezone.utc).isoformat()
                response_path.write_text(json.dumps({
                    "schema_version": 1,
                    "correlation_id": correlation_id,
                    "thread_id": "0123456789abcdef0123456789abcdef",
                    "captured_at": captured_at,
                    "response_text": "Real Git receipt publication contract passed",
                }), encoding="utf-8")
                return "EVA_GPT_HANDOFF_SUBMITTED\\nEVA_GPT_HANDOFF_RESPONSE_RECEIVED"

            real_run = __import__("gpt_activation_consumer")._run

            def activation_only_stub(args, timeout=60):
                if args and args[0].lower() in {"powershell.exe", "powershell", "pwsh.exe", "pwsh"}:
                    return fake_activation(args, timeout=timeout)
                return real_run(args, timeout=timeout)

            with patch("gpt_activation_consumer._run", side_effect=activation_only_stub):
                self.assertEqual(consumer.process_one(), "response_received")

            remote_receipt = json.loads(git(
                "--git-dir", str(bare), "show",
                f"results:activations/{event['event_id']}.json",
            ))
            self.assertEqual(remote_receipt["status"], "response_received")
            self.assertEqual(remote_receipt["schema_version"], 2)
            self.assertEqual(remote_receipt["event_id"], event["event_id"])
            self.assertEqual(
                set(remote_receipt),
                {
                    "schema_version", "event_id", "correlation_id", "status",
                    "recorded_at", "response_received_at", "response_sha256",
                    "response_text", "thread_id", "receipt_sha256",
                },
            )
            self.assertEqual(
                remote_receipt["response_sha256"],
                hashlib.sha256(remote_receipt["response_text"].encode("utf-8")).hexdigest(),
            )

            # Refresh the local remote-tracking ref after the consumer's successful push.
            git(
                "-C", str(relay_path), "fetch", "origin",
                "+refs/heads/results:refs/remotes/origin/results",
            )
            inbox = root / "gpt-inbox"
            importer = Relay(relay_path, "origin")
            self.assertEqual(importer.import_gpt_responses(inbox), 1)
            imported_path = inbox / f"{event['event_id']}.json"
            imported = json.loads(imported_path.read_text(encoding="utf-8"))
            self.assertEqual(imported, remote_receipt)
            self.assertEqual(imported["thread_id"], remote_receipt["thread_id"])

            # Adversarial follow-up: metadata-only mutation must also be rejected.
            # The response body hash remains valid; the full-receipt digest must fail.
            tampered = dict(remote_receipt)
            tampered["thread_id"] = "fedcba9876543210fedcba9876543210"
            self.assertEqual(
                tampered["response_sha256"],
                hashlib.sha256(tampered["response_text"].encode("utf-8")).hexdigest(),
            )
            receipt_path = relay_path / "activations" / f"{event['event_id']}.json"
            receipt_path.write_text(
                json.dumps(tampered, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            git("-C", str(relay_path), "add", "--", f"activations/{event['event_id']}.json")
            git("-C", str(relay_path), "commit", "-m", "Tamper with synthetic response receipt")
            git("-C", str(relay_path), "push", "origin", "results")
            git(
                "-C", str(relay_path), "fetch", "origin",
                "+refs/heads/results:refs/remotes/origin/results",
            )
            rejected_inbox = root / "tampered-inbox"
            self.assertEqual(Relay(relay_path, "origin").import_gpt_responses(rejected_inbox), 0)
            self.assertFalse(rejected_inbox.exists())

            # Downgrade attempt: remove the full-record digest but leave schema v2.
            # The importer must not reinterpret a new receipt as a legacy v1 receipt.
            downgraded = dict(remote_receipt)
            downgraded["thread_id"] = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
            downgraded.pop("receipt_sha256")
            receipt_path.write_text(
                json.dumps(downgraded, ensure_ascii=False, sort_keys=True, indent=2) + "\\n",
                encoding="utf-8",
            )
            git("-C", str(relay_path), "add", "--", f"activations/{event['event_id']}.json")
            git("-C", str(relay_path), "commit", "-m", "Strip digest from synthetic v2 receipt")
            git("-C", str(relay_path), "push", "origin", "results")
            git("-C", str(relay_path), "fetch", "origin",
                "+refs/heads/results:refs/remotes/origin/results")
            downgrade_inbox = root / "downgraded-inbox"
            self.assertEqual(Relay(relay_path, "origin").import_gpt_responses(downgrade_inbox), 0)
            self.assertFalse(downgrade_inbox.exists())

            # Exact v1 receipts from already-installed consumers remain importable.
            legacy = dict(remote_receipt)
            legacy["schema_version"] = 1
            legacy.pop("receipt_sha256")
            receipt_path.write_text(
                json.dumps(legacy, ensure_ascii=False, sort_keys=True, indent=2) + "\\n",
                encoding="utf-8",
            )
            git("-C", str(relay_path), "add", "--", f"activations/{event['event_id']}.json")
            git("-C", str(relay_path), "commit", "-m", "Restore exact legacy v1 receipt")
            git("-C", str(relay_path), "push", "origin", "results")
            git("-C", str(relay_path), "fetch", "origin",
                "+refs/heads/results:refs/remotes/origin/results")
            legacy_inbox = root / "legacy-inbox"
            self.assertEqual(Relay(relay_path, "origin").import_gpt_responses(legacy_inbox), 1)
            self.assertEqual(
                json.loads((legacy_inbox / f"{event['event_id']}.json").read_text(encoding="utf-8")),
                legacy,
            )


if __name__ == "__main__":
    unittest.main()
