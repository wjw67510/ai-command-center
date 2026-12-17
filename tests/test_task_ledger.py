import json
import pathlib
import tempfile
import unittest

from scripts.task_ledger import LedgerError, create_task, transition_task


class TaskLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.temp.name) / "ledger.json"

    def tearDown(self):
        self.temp.cleanup()

    def create(self, task_id="TASK-0001", key="idem-1", parent=None, dependencies=None):
        return create_task(self.path, task_id, "Build a verified deliverable", key, parent, dependencies)

    def test_create_records_planned_task_and_identity(self):
        task = self.create()
        self.assertEqual(task["state"], "planned")
        self.assertEqual(task["attempt_count"], 0)
        stored = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(stored["idempotency_keys"]["idem-1"], "TASK-0001")

    def test_duplicate_task_and_idempotency_key_are_rejected(self):
        self.create()
        with self.assertRaisesRegex(LedgerError, "already exists"):
            self.create()
        with self.assertRaisesRegex(LedgerError, "idempotency key"):
            self.create("TASK-0002")

    def test_success_requires_evidence_and_terminal_state_cannot_reopen(self):
        self.create()
        transition_task(self.path, "TASK-0001", "queued")
        transition_task(self.path, "TASK-0001", "running")
        with self.assertRaisesRegex(LedgerError, "evidence"):
            transition_task(self.path, "TASK-0001", "succeeded")
        transition_task(self.path, "TASK-0001", "succeeded", ["https://example.test/run/1"])
        with self.assertRaisesRegex(LedgerError, "invalid transition"):
            transition_task(self.path, "TASK-0001", "queued")

    def test_dependencies_must_succeed_before_child_runs(self):
        self.create()
        self.create("TASK-0002", "idem-2", parent="TASK-0001", dependencies=["TASK-0001"])
        transition_task(self.path, "TASK-0002", "queued")
        with self.assertRaisesRegex(LedgerError, "dependencies are not complete"):
            transition_task(self.path, "TASK-0002", "running")
        transition_task(self.path, "TASK-0001", "queued")
        transition_task(self.path, "TASK-0001", "running")
        transition_task(self.path, "TASK-0001", "succeeded", ["artifact://parent"])
        transition_task(self.path, "TASK-0002", "running")
        self.assertEqual(
            json.loads(self.path.read_text(encoding="utf-8"))["tasks"]["TASK-0002"]["attempt_count"], 1
        )

    def test_failed_task_can_be_requeued_with_original_identity(self):
        self.create()
        transition_task(self.path, "TASK-0001", "queued")
        transition_task(self.path, "TASK-0001", "running")
        transition_task(self.path, "TASK-0001", "failed", reason="temporary runner failure")
        transition_task(self.path, "TASK-0001", "queued")
        self.assertEqual(
            json.loads(self.path.read_text(encoding="utf-8"))["tasks"]["TASK-0001"]["state"], "queued"
        )

    def test_unknown_dependency_and_parent_are_rejected(self):
        with self.assertRaisesRegex(LedgerError, "unknown dependencies"):
            self.create(dependencies=["MISSING"])
        with self.assertRaisesRegex(LedgerError, "unknown parent"):
            self.create(parent="MISSING")

    def test_running_cannot_skip_queue_and_empty_evidence_is_rejected(self):
        self.create()
        with self.assertRaisesRegex(LedgerError, "invalid transition"):
            transition_task(self.path, "TASK-0001", "running")
        with self.assertRaisesRegex(LedgerError, "non-empty"):
            transition_task(self.path, "TASK-0001", "queued", [" "])

    def test_attempts_record_run_id_and_verified_receipt_reference(self):
        self.create()
        transition_task(self.path, "TASK-0001", "queued")
        running = transition_task(
            self.path, "TASK-0001", "running", run_id="run-101", attempt_id="attempt-a"
        )
        self.assertEqual(running["attempts"][0]["run_id"], "run-101")
        self.assertEqual(running["attempts"][0]["attempt_id"], "attempt-a")
        done = transition_task(
            self.path, "TASK-0001", "succeeded",
            ["artifact://deliverable"], run_id="run-101",
            receipt_ref="artifact://receipt",
        )
        self.assertEqual(done["last_run_id"], "run-101")
        self.assertEqual(done["receipt_ref"], "artifact://receipt")
        self.assertEqual(done["attempts"][0]["state"], "succeeded")
        self.assertEqual(done["attempts"][0]["receipt_ref"], "artifact://receipt")

    def test_retry_creates_a_distinct_attempt_and_keeps_history(self):
        self.create()
        transition_task(self.path, "TASK-0001", "queued")
        transition_task(self.path, "TASK-0001", "running", run_id="run-1")
        transition_task(self.path, "TASK-0001", "failed", reason="runner failed")
        transition_task(self.path, "TASK-0001", "queued")
        task = transition_task(
            self.path, "TASK-0001", "running", run_id="run-2", attempt_id="retry-2"
        )
        self.assertEqual(task["attempt_count"], 2)
        self.assertEqual([a["attempt_id"] for a in task["attempts"]],
                         ["TASK-0001:attempt:1", "retry-2"])
        self.assertEqual(task["attempts"][0]["state"], "failed")
        self.assertEqual(task["attempts"][1]["state"], "running")

    def test_duplicate_attempt_id_and_success_without_attempt_are_rejected(self):
        self.create()
        transition_task(self.path, "TASK-0001", "queued")
        transition_task(self.path, "TASK-0001", "running", attempt_id="fixed")
        transition_task(self.path, "TASK-0001", "failed")
        transition_task(self.path, "TASK-0001", "queued")
        with self.assertRaisesRegex(LedgerError, "already exists"):
            transition_task(self.path, "TASK-0001", "running", attempt_id="fixed")
        self.create("TASK-0002", "idem-2")
        transition_task(self.path, "TASK-0002", "queued")
        transition_task(self.path, "TASK-0002", "running")
        stored = json.loads(self.path.read_text(encoding="utf-8"))
        stored["tasks"]["TASK-0002"]["attempts"] = []
        self.path.write_text(json.dumps(stored), encoding="utf-8")
        with self.assertRaisesRegex(LedgerError, "recorded running attempt"):
            transition_task(self.path, "TASK-0002", "succeeded", ["artifact://fake"])

    def test_retry_limit_blocks_unbounded_requeue(self):
        create_task(self.path, "LIMITED", "bounded task", "limited-key", max_attempts=1)
        transition_task(self.path, "LIMITED", "queued")
        transition_task(self.path, "LIMITED", "running")
        transition_task(self.path, "LIMITED", "failed", reason="failed once")
        with self.assertRaisesRegex(LedgerError, "maximum task attempts"):
            transition_task(self.path, "LIMITED", "queued")

    def test_invalid_retry_limit_is_rejected(self):
        with self.assertRaisesRegex(LedgerError, "max_attempts"):
            create_task(self.path, "BAD", "bad task", "bad-key", max_attempts=0)

    def test_malformed_ledger_is_rejected(self):
        self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaisesRegex(LedgerError, "cannot read ledger"):
            self.create()


if __name__ == "__main__":
    unittest.main()
