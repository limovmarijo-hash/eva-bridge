import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from staging_relay_task_transport import (
    RESULT_BRANCH, REQUEST_BRANCH, GitCliBackend, RelayConflict, RelayTransportError,
    StagingRelayTaskTransport,
)
from eva_local_bridge import validate_task
from thread_continuation_adapter import ThreadContinuationError
from unittest.mock import patch
from thread_continuation_coordinator import ThreadContinuationCoordinator
from thread_identity_state import save_confirmed_thread_state


class FakeBackend:
    def __init__(self):
        self.files = {}

    def create_immutable_file(self, branch, path, content):
        key = (branch, path)
        if key in self.files:
            if self.files[key] != content:
                raise RelayConflict("relay_immutable_task_conflict")
            return "identical"
        self.files[key] = content
        return "created"

    def read_file(self, branch, path):
        return self.files.get((branch, path))


class ThreadContinuationCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 12, 29, 7, 0, tzinfo=dt.timezone.utc)
        self.task_id = "a" * 32
        self.thread_id = "0123456789abcdef0123456789abcdef"
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state_path = Path(self.temp.name) / "thread-state.json"
        response = "Verified response from the existing conversation."
        receipt = {
            "schema_version": 1,
            "status": "response_received",
            "thread_id": self.thread_id,
            "event_id": "b" * 32,
            "correlation_id": str(uuid.uuid4()),
            "response_text": response,
            "response_sha256": hashlib.sha256(response.encode("utf-8")).hexdigest(),
            "response_received_at": self.now.isoformat().replace("+00:00", "Z"),
        }
        save_confirmed_thread_state(
            self.state_path, thread_id=self.thread_id, receipt=receipt, now=self.now,
        )
        self.backend = FakeBackend()
        self.transport = StagingRelayTaskTransport(self.backend)
        self.coordinator = ThreadContinuationCoordinator(
            state_path=self.state_path, transport=self.transport,
        )

    def valid_bridge_result(self, *, thread_id=None):
        observed = self.thread_id if thread_id is None else thread_id
        return {
            "action": "continue_existing_chatgpt_thread_and_send",
            "expected_thread_id": self.thread_id,
            "thread_id": observed,
            "same_thread": observed == self.thread_id,
            "completed": True,
            "enter_sent_after_text": True,
            "input_events_sent": 2,
            "target_hwnd": 1444488,
            "foreground_before_action": 1444488,
            "foreground_after_action": 1444488,
        }

    def store_result(self, payload):
        self.backend.files[(
            "results-v2", f"results/{self.task_id}.json",
        )] = json.dumps(payload).encode("utf-8")

    def test_submit_returns_queued_and_never_claims_sent(self):
        result = self.coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now, task_id=self.task_id,
        )
        self.assertEqual(result["status"], "queued")
        self.assertEqual(result["task_id"], self.task_id)
        self.assertNotIn("sent", result["status"])
        task = self.transport.read_published_task(self.task_id)
        self.assertEqual(task["parameters"]["expected_thread_id"], self.thread_id)

    def test_poll_reports_pending_when_bridge_result_is_absent(self):
        self.coordinator.submit("Nastavi.", now=self.now, task_id=self.task_id)
        result = self.coordinator.poll(self.task_id, now=self.now)
        self.assertEqual(result, {"status": "pending", "task_id": self.task_id})

    def test_poll_expires_pending_task_at_its_deadline(self):
        self.coordinator.submit("Nastavi.", now=self.now, task_id=self.task_id)
        result = self.coordinator.poll(
            self.task_id, now=self.now + dt.timedelta(minutes=5),
        )
        self.assertEqual(result, {
            "status": "failed", "task_id": self.task_id,
            "error_code": "task_expired",
        })

    def test_poll_rejects_success_completed_after_task_expiry(self):
        self.coordinator.submit("Nastavi.", now=self.now, task_id=self.task_id)
        self.store_result({
            "schema_version": 1,
            "task_id": self.task_id,
            "operation": "desktop_action",
            "status": "success",
            "completed_at": (self.now + dt.timedelta(minutes=6)).isoformat(),
            "result": self.valid_bridge_result(),
        })
        result = self.coordinator.poll(
            self.task_id, now=self.now + dt.timedelta(minutes=4),
        )
        self.assertEqual(result, {
            "status": "failed", "task_id": self.task_id,
            "error_code": "task_expired",
        })

    def test_poll_confirms_only_matching_thread_and_foreground_window(self):
        self.coordinator.submit("Nastavi.", now=self.now, task_id=self.task_id)
        self.store_result({
            "schema_version": 1,
            "task_id": self.task_id,
            "operation": "desktop_action",
            "status": "success",
            "completed_at": self.now.isoformat(),
            "result": self.valid_bridge_result(),
        })
        result = self.coordinator.poll(self.task_id, now=self.now)
        self.assertEqual(result["status"], "same_thread_send_confirmed")
        self.assertEqual(result["confirmation"]["thread_id"], self.thread_id)
        self.assertEqual(result["confirmation"]["target_hwnd"], 1444488)

    def test_poll_rejects_bridge_success_with_wrong_thread(self):
        self.coordinator.submit("Nastavi.", now=self.now, task_id=self.task_id)
        self.store_result({
            "schema_version": 1,
            "task_id": self.task_id,
            "operation": "desktop_action",
            "status": "success",
            "completed_at": self.now.isoformat(),
            "result": self.valid_bridge_result(thread_id="f" * 32),
        })
        with self.assertRaisesRegex(ThreadContinuationError, "continuation_thread_identity_mismatch"):
            self.coordinator.poll(self.task_id, now=self.now)

    def test_poll_preserves_terminal_bridge_error(self):
        self.coordinator.submit("Nastavi.", now=self.now, task_id=self.task_id)
        self.store_result({
            "schema_version": 1,
            "task_id": self.task_id,
            "operation": "rejected_or_failed",
            "status": "error",
            "completed_at": self.now.isoformat(),
            "error_code": "task_expired",
        })
        result = self.coordinator.poll(self.task_id, now=self.now)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_code"], "task_expired")

    def test_poll_does_not_trust_a_caller_supplied_thread_id(self):
        result = self.coordinator.poll(self.task_id, now=self.now)
        self.assertEqual(result["status"], "task_not_found")
        self.assertNotIn("thread_id", result)


    def test_coordinator_composes_real_git_transport_without_worktree_mutation(self):
        if shutil.which("git") is None:
            self.skipTest("Git CLI is unavailable")
        root = Path(self.temp.name)
        remote = root / "relay.git"
        work = root / "work"
        subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
        subprocess.run(["git", "init", str(work)], check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(work), "config", "user.name", "Relay Test"],
            check=True, capture_output=True,
        )
        subprocess.run(
            ["git", "-C", str(work), "config", "user.email", "relay-test@localhost"],
            check=True, capture_output=True,
        )
        (work / "README.md").write_text("seed\\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(work), "add", "README.md"], check=True)
        subprocess.run(
            ["git", "-C", str(work), "commit", "-m", "seed"],
            check=True, capture_output=True,
        )
        subprocess.run(
            ["git", "-C", str(work), "remote", "add", "origin", str(remote)],
            check=True, capture_output=True,
        )
        for branch in (REQUEST_BRANCH, RESULT_BRANCH):
            subprocess.run(
                ["git", "-C", str(work), "push", "origin", f"HEAD:refs/heads/{branch}"],
                check=True, capture_output=True,
            )

        def git_output(*args):
            return subprocess.run(
                ["git", "-C", str(work), *args],
                check=True, capture_output=True, text=True,
            ).stdout.strip()

        head_before = git_output("rev-parse", "HEAD")
        branch_before = git_output("branch", "--show-current")
        backend = GitCliBackend(work)
        transport = StagingRelayTaskTransport(backend)
        coordinator = ThreadContinuationCoordinator(
            state_path=self.state_path, transport=transport,
        )

        queued = coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now, task_id=self.task_id,
        )
        self.assertEqual(queued["status"], "queued")
        original_task_bytes = backend.read_file(
            REQUEST_BRANCH, f"tasks/{self.task_id}.json",
        )
        self.assertIsNotNone(original_task_bytes)
        # Replaying the exact same immutable task is idempotent over the real
        # Git CLI relay; reusing its ID for different bytes must conflict.
        replayed = coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now, task_id=self.task_id,
        )
        self.assertEqual(replayed, queued)

        # Reconstruct the coordinator over the same persisted state and relay.
        # This is an object-recreation boundary, not a separate-process test.
        restarted_coordinator = ThreadContinuationCoordinator(
            state_path=self.state_path, transport=transport,
        )
        restarted_replay = restarted_coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now, task_id=self.task_id,
        )
        self.assertEqual(restarted_replay, queued)
        restarted_task_bytes = backend.read_file(
            REQUEST_BRANCH, f"tasks/{self.task_id}.json",
        )
        self.assertEqual(restarted_task_bytes, original_task_bytes)

        # Cross an actual OS-process boundary: a fresh interpreter rebuilds
        # the backend, transport, and coordinator from the persisted state
        # path and the existing Git remote, then replays the same immutable
        # task. This remains a synthetic temporary relay, not a private relay
        # or a live Bridge/desktop/ChatGPT activation.
        child_script = """
import datetime as dt
import json
import sys
from staging_relay_task_transport import GitCliBackend, StagingRelayTaskTransport
from thread_continuation_coordinator import ThreadContinuationCoordinator

work, state_path, task_id, now_text = sys.argv[1:]
now = dt.datetime.fromisoformat(now_text)
transport = StagingRelayTaskTransport(GitCliBackend(work))
coordinator = ThreadContinuationCoordinator(state_path=state_path, transport=transport)
result = coordinator.submit(
    "Nastavi postojeći razgovor.", now=now, task_id=task_id,
)
print(json.dumps(result, sort_keys=True))
"""
        child = subprocess.run(
            [
                sys.executable, "-c", child_script, str(work),
                str(self.state_path), self.task_id, self.now.isoformat(),
            ],
            cwd=Path(__file__).resolve().parents[1],
            check=True, capture_output=True, text=True, timeout=90,
        )
        self.assertEqual(json.loads(child.stdout), queued)
        process_replay_bytes = backend.read_file(
            REQUEST_BRANCH, f"tasks/{self.task_id}.json",
        )
        self.assertEqual(process_replay_bytes, original_task_bytes)

        # Two independent Git clones and OS processes race to publish the same
        # immutable task. Both must converge on one identical queued receipt;
        # the remote must contain exactly one canonical task payload.
        concurrent_task_id = "c" * 32
        concurrent_clones = [root / "concurrent-a", root / "concurrent-b"]
        for clone in concurrent_clones:
            subprocess.run(
                ["git", "clone", str(remote), str(clone)],
                check=True, capture_output=True,
            )
            subprocess.run(
                ["git", "-C", str(clone), "config", "user.name", "Relay Test"],
                check=True, capture_output=True,
            )
            subprocess.run(
                ["git", "-C", str(clone), "config", "user.email", "relay-test@localhost"],
                check=True, capture_output=True,
            )
        concurrent_processes = [
            subprocess.Popen(
                [
                    sys.executable, "-c", child_script, str(clone),
                    str(self.state_path), concurrent_task_id, self.now.isoformat(),
                ],
                cwd=Path(__file__).resolve().parents[1],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            for clone in concurrent_clones
        ]
        concurrent_outputs = [
            process.communicate(timeout=90)
            for process in concurrent_processes
        ]
        for process, (stdout, stderr) in zip(concurrent_processes, concurrent_outputs):
            self.assertEqual(
                process.returncode, 0,
                f"concurrent relay publisher failed: {stderr}",
            )
        concurrent_receipts = [
            json.loads(stdout) for stdout, _stderr in concurrent_outputs
        ]
        self.assertEqual(concurrent_receipts[0], concurrent_receipts[1])
        self.assertEqual(concurrent_receipts[0]["status"], "queued")
        self.assertEqual(concurrent_receipts[0]["task_id"], concurrent_task_id)
        concurrent_bytes = backend.read_file(
            REQUEST_BRANCH, f"tasks/{concurrent_task_id}.json",
        )
        self.assertIsNotNone(concurrent_bytes)
        concurrent_payload = json.loads(concurrent_bytes.decode("utf-8"))
        self.assertEqual(concurrent_payload["task_id"], concurrent_task_id)
        self.assertEqual(
            concurrent_payload["parameters"]["expected_thread_id"], self.thread_id,
        )

        # Race two independent processes that reuse one immutable task ID
        # with different payloads. Exactly one may publish; the loser must
        # report RelayConflict and must never replace the winner's bytes.
        conflict_task_id = "9" * 32
        conflict_clones = [root / "conflict-a", root / "conflict-b"]
        conflict_texts = [
            "Konkurentni sadržaj A za isti ID.",
            "Konkurentni sadržaj B za isti ID.",
        ]
        for clone in conflict_clones:
            subprocess.run(
                ["git", "clone", str(remote), str(clone)],
                check=True, capture_output=True,
            )
            subprocess.run(
                ["git", "-C", str(clone), "config", "user.name", "Relay Test"],
                check=True, capture_output=True,
            )
            subprocess.run(
                ["git", "-C", str(clone), "config", "user.email", "relay-test@localhost"],
                check=True, capture_output=True,
            )
        conflict_child_script = """
import datetime as dt
import json
import sys
from staging_relay_task_transport import GitCliBackend, RelayConflict, StagingRelayTaskTransport
from thread_continuation_coordinator import ThreadContinuationCoordinator

work, state_path, task_id, now_text, task_text = sys.argv[1:]
now = dt.datetime.fromisoformat(now_text)
coordinator = ThreadContinuationCoordinator(
    state_path=state_path,
    transport=StagingRelayTaskTransport(GitCliBackend(work)),
)
try:
    receipt = coordinator.submit(task_text, now=now, task_id=task_id)
except RelayConflict:
    print(json.dumps({"status": "conflict", "error_code": "relay_immutable_task_conflict"}))
else:
    print(json.dumps({"status": "queued", "task_id": receipt["task_id"]}, sort_keys=True))
"""
        conflict_processes = [
            subprocess.Popen(
                [
                    sys.executable, "-c", conflict_child_script, str(clone),
                    str(self.state_path), conflict_task_id, self.now.isoformat(),
                    task_text,
                ],
                cwd=Path(__file__).resolve().parents[1],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            for clone, task_text in zip(conflict_clones, conflict_texts)
        ]
        conflict_outputs = [
            process.communicate(timeout=90) for process in conflict_processes
        ]
        for process, (_stdout, stderr) in zip(conflict_processes, conflict_outputs):
            self.assertEqual(process.returncode, 0, f"conflict publisher failed: {stderr}")
        conflict_receipts = [
            json.loads(stdout) for stdout, _stderr in conflict_outputs
        ]
        self.assertEqual(
            sorted(receipt["status"] for receipt in conflict_receipts),
            ["conflict", "queued"],
        )
        winning_index = next(
            index for index, receipt in enumerate(conflict_receipts)
            if receipt["status"] == "queued"
        )
        losing_receipt = conflict_receipts[1 - winning_index]
        self.assertEqual(
            losing_receipt["error_code"], "relay_immutable_task_conflict",
        )
        conflict_bytes = backend.read_file(
            REQUEST_BRANCH, f"tasks/{conflict_task_id}.json",
        )
        self.assertIsNotNone(conflict_bytes)
        conflict_payload = json.loads(conflict_bytes.decode("utf-8"))
        self.assertEqual(conflict_payload["task_id"], conflict_task_id)
        self.assertEqual(conflict_payload["parameters"]["text"], conflict_texts[winning_index])

        with self.assertRaises(RelayConflict):
            coordinator.submit(
                "Drugačiji sadržaj za isti identifikator.",
                now=self.now, task_id=self.task_id,
            )
        published_task_bytes_after_conflict = backend.read_file(
            REQUEST_BRANCH, f"tasks/{self.task_id}.json",
        )
        self.assertEqual(
            published_task_bytes_after_conflict,
            original_task_bytes,
            "conflicting task-ID reuse must not alter the original immutable bytes",
        )
        published = transport.read_published_task(self.task_id)
        self.assertEqual(
            published["parameters"]["expected_thread_id"], self.thread_id,
        )

        # Validate the exact bytes read back from the real Git relay using the
        # production Bridge schema validator. Freeze only its clock so this
        # assertion tests the wire contract rather than wall-clock expiry.
        raw_published = backend.read_file(
            REQUEST_BRANCH, f"tasks/{self.task_id}.json",
        )
        self.assertIsNotNone(raw_published)
        with patch("eva_local_bridge.utc_now", return_value=self.now):
            bridge_accepted = validate_task(raw_published.decode("utf-8"))
        self.assertEqual(bridge_accepted, published)

        # Simulate only the Bridge result publisher; no desktop action is executed.
        result_payload = {
            "schema_version": 1,
            "task_id": self.task_id,
            "operation": "desktop_action",
            "status": "success",
            "completed_at": self.now.isoformat(),
            "result": self.valid_bridge_result(),
        }
        backend.create_immutable_file(
            RESULT_BRANCH,
            f"results/{self.task_id}.json",
            json.dumps(result_payload, sort_keys=True).encode("utf-8"),
        )
        confirmed = coordinator.poll(self.task_id, now=self.now)
        self.assertEqual(confirmed["status"], "same_thread_send_confirmed")
        self.assertEqual(confirmed["confirmation"]["thread_id"], self.thread_id)

        # Exercise the expiry gate through the same real Git transport. A
        # synthetically published success completed after the task's immutable
        # five-minute deadline must remain failed even when polled before it.
        expired_task_id = "d" * 32
        expired_queued = coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now,
            task_id=expired_task_id,
        )
        self.assertEqual(expired_queued["status"], "queued")
        expired_result = {
            "schema_version": 1,
            "task_id": expired_task_id,
            "operation": "desktop_action",
            "status": "success",
            "completed_at": (self.now + dt.timedelta(minutes=6)).isoformat(),
            "result": self.valid_bridge_result(),
        }
        backend.create_immutable_file(
            RESULT_BRANCH,
            f"results/{expired_task_id}.json",
            json.dumps(expired_result, sort_keys=True).encode("utf-8"),
        )
        expired = coordinator.poll(
            expired_task_id, now=self.now + dt.timedelta(minutes=4),
        )
        self.assertEqual(expired, {
            "status": "failed", "task_id": expired_task_id,
            "error_code": "task_expired",
        })

        # The exact exclusive deadline must also fail closed over the real
        # Git CLI transport, even when no Bridge result has been published.
        deadline_task_id = "e" * 32
        deadline_queued = coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now,
            task_id=deadline_task_id,
        )
        self.assertEqual(deadline_queued["status"], "queued")
        deadline = coordinator.poll(
            deadline_task_id, now=self.now + dt.timedelta(minutes=5),
        )
        self.assertEqual(deadline, {
            "status": "failed", "task_id": deadline_task_id,
            "error_code": "task_expired",
        })

        # One microsecond before the exclusive deadline must still be pending.
        # This pairs with the exact-deadline failure above and guards the
        # coordinator's strict boundary over the real Git CLI transport.
        predeadline_task_id = "f" * 32
        predeadline_queued = coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now,
            task_id=predeadline_task_id,
        )
        self.assertEqual(predeadline_queued["status"], "queued")
        predeadline = coordinator.poll(
            predeadline_task_id,
            now=self.now + dt.timedelta(minutes=5) - dt.timedelta(microseconds=1),
        )
        self.assertEqual(predeadline, {
            "status": "pending", "task_id": predeadline_task_id,
        })

        # Exercise result timestamps outside the immutable task window through
        # the production coordinator and the real temporary Git CLI transport.
        before_creation_task_id = "1" * 32
        coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now,
            task_id=before_creation_task_id,
        )
        backend.create_immutable_file(
            RESULT_BRANCH,
            f"results/{before_creation_task_id}.json",
            json.dumps({
                "schema_version": 1,
                "task_id": before_creation_task_id,
                "operation": "desktop_action",
                "status": "success",
                "completed_at": (self.now - dt.timedelta(microseconds=1)).isoformat(),
                "result": self.valid_bridge_result(),
            }, sort_keys=True).encode("utf-8"),
        )
        with self.assertRaisesRegex(
            RelayTransportError, "transport_result_before_task_creation",
        ):
            coordinator.poll(
                before_creation_task_id,
                now=self.now + dt.timedelta(seconds=1),
            )

        future_task_id = "2" * 32
        coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now,
            task_id=future_task_id,
        )
        backend.create_immutable_file(
            RESULT_BRANCH,
            f"results/{future_task_id}.json",
            json.dumps({
                "schema_version": 1,
                "task_id": future_task_id,
                "operation": "desktop_action",
                "status": "success",
                "completed_at": (self.now + dt.timedelta(microseconds=1)).isoformat(),
                "result": self.valid_bridge_result(),
            }, sort_keys=True).encode("utf-8"),
        )
        with self.assertRaisesRegex(
            RelayTransportError, "transport_result_from_future",
        ):
            coordinator.poll(future_task_id, now=self.now)


        # Exercise terminal Bridge errors and task/result correlation through
        # the same production coordinator and temporary Git CLI relay.
        error_task_id = "3" * 32
        coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now, task_id=error_task_id,
        )
        backend.create_immutable_file(
            RESULT_BRANCH,
            f"results/{error_task_id}.json",
            json.dumps({
                "schema_version": 1,
                "task_id": error_task_id,
                "operation": "rejected_or_failed",
                "status": "error",
                "completed_at": self.now.isoformat(),
                "error_code": "bridge_action_rejected",
            }, sort_keys=True).encode("utf-8"),
        )
        self.assertEqual(
            coordinator.poll(error_task_id, now=self.now),
            {
                "status": "failed", "task_id": error_task_id,
                "error_code": "bridge_action_rejected",
            },
        )

        mismatch_task_id = "4" * 32
        coordinator.submit(
            "Nastavi postojeći razgovor.", now=self.now, task_id=mismatch_task_id,
        )
        backend.create_immutable_file(
            RESULT_BRANCH,
            f"results/{mismatch_task_id}.json",
            json.dumps({
                "schema_version": 1,
                "task_id": "5" * 32,
                "operation": "desktop_action",
                "status": "success",
                "completed_at": self.now.isoformat(),
                "result": self.valid_bridge_result(),
            }, sort_keys=True).encode("utf-8"),
        )
        with self.assertRaisesRegex(
            RelayTransportError, "transport_result_correlation_mismatch",
        ):
            coordinator.poll(mismatch_task_id, now=self.now)

        self.assertEqual(git_output("rev-parse", "HEAD"), head_before)
        self.assertEqual(git_output("branch", "--show-current"), branch_before)
        self.assertEqual(git_output("status", "--porcelain"), "")
        remote_heads = git_output("ls-remote", "--heads", "origin")
        self.assertEqual(
            {line.split()[-1] for line in remote_heads.splitlines()},
            {f"refs/heads/{REQUEST_BRANCH}", f"refs/heads/{RESULT_BRANCH}"},
        )


if __name__ == "__main__":
    unittest.main()
