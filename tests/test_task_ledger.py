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

    def test_malformed_ledger_is_rejected(self):
        self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaisesRegex(LedgerError, "cannot read ledger"):
            self.create()


if __name__ == "__main__":
    unittest.main()
