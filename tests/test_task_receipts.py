import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WRITER = ROOT / "scripts" / "write_task_receipt.py"
VERIFIER = ROOT / "scripts" / "verify_task_receipt.py"

class TaskReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.env = os.environ.copy()
        self.env.update({
            "TASK_ID": "12345", "TASK_MODE": "ai-agent", "TASK_GOAL": "Create a useful report",
            "JOB_STATUS": "success", "GITHUB_REPOSITORY": "owner/project",
            "GITHUB_RUN_ID": "67890", "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_SHA": "abcdef1234567890abcdef1234567890abcdef12",
            "PARENT_TASK_ID": "parent-123", "DEPARTMENT_ID": "research",
            "IDEMPOTENCY_KEY": "idem-child-123",
        })

    def tearDown(self):
        self.temp.cleanup()

    def write_receipt(self):
        subprocess.run([sys.executable, str(WRITER)], cwd=self.root, env=self.env, check=True)
        return self.root / "command-center-receipt" / "receipt.json"

    def verify(self, receipt, artifact_dir):
        return subprocess.run([
            sys.executable, str(VERIFIER), "--receipt", str(receipt),
            "--artifact-dir", str(artifact_dir), "--task-id", "12345",
            "--repository", "owner/project", "--run-id", "67890",
        ], capture_output=True, text=True)

    def test_deliverable_is_recorded_and_verifies(self):
        deliverables = self.root / "deliverables"
        deliverables.mkdir()
        (deliverables / "report.md").write_text("# Evidence\n")
        receipt_path = self.write_receipt()
        receipt = json.loads(receipt_path.read_text())
        self.assertEqual(receipt["delivery_status"], "delivered")
        self.assertEqual(receipt["deliverable_files"], ["deliverables/report.md"])
        result = self.verify(receipt_path, self.root)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_parent_department_and_idempotency_are_written_and_verified(self):
        deliverables = self.root / "deliverables"
        deliverables.mkdir()
        (deliverables / "report.md").write_text("report")
        receipt_path = self.write_receipt()
        receipt = json.loads(receipt_path.read_text())
        self.assertEqual(receipt["parent_task_id"], "parent-123")
        self.assertEqual(receipt["department_id"], "research")
        self.assertEqual(receipt["idempotency_key"], "idem-child-123")
        good = subprocess.run([
            sys.executable, str(VERIFIER), "--receipt", str(receipt_path),
            "--artifact-dir", str(self.root), "--task-id", "12345",
            "--repository", "owner/project", "--run-id", "67890",
            "--parent-task-id", "parent-123", "--department-id", "research",
            "--idempotency-key", "idem-child-123",
        ], capture_output=True, text=True)
        self.assertEqual(good.returncode, 0, good.stderr)
        bad = subprocess.run([
            sys.executable, str(VERIFIER), "--receipt", str(receipt_path),
            "--artifact-dir", str(self.root), "--task-id", "12345",
            "--repository", "owner/project", "--run-id", "67890",
            "--parent-task-id", "wrong-parent", "--department-id", "research",
            "--idempotency-key", "idem-child-123",
        ], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 5)
        self.assertIn("parent_task_id", bad.stderr)

    def test_success_without_evidence_is_needs_attention(self):
        receipt_path = self.write_receipt()
        receipt = json.loads(receipt_path.read_text())
        self.assertEqual(receipt["delivery_status"], "needs_attention")
        result = self.verify(receipt_path, self.root)
        self.assertEqual(result.returncode, 5)
        self.assertIn("delivery_status", result.stderr)

    def test_wrong_task_id_is_rejected(self):
        deliverables = self.root / "deliverables"
        deliverables.mkdir()
        (deliverables / "report.md").write_text("report")
        receipt_path = self.write_receipt()
        result = subprocess.run([
            sys.executable, str(VERIFIER), "--receipt", str(receipt_path),
            "--artifact-dir", str(self.root), "--task-id", "999",
            "--repository", "owner/project", "--run-id", "67890",
        ], capture_output=True, text=True)
        self.assertEqual(result.returncode, 5)
        self.assertIn("task_id", result.stderr)

    def make_pr_receipt(self):
        result_dir = self.root / "ai-agent-result"
        result_dir.mkdir()
        (result_dir / "changes.patch").write_text("diff --git a/docs/a b/docs/a\n")
        (result_dir / "PR_URL.txt").write_text(
            "https://github.com/owner/project/pull/42\n", encoding="utf-8"
        )
        return self.write_receipt()

    def verify_with_pr_metadata(self, receipt, metadata):
        metadata_path = self.root / "pr-metadata.json"
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        return subprocess.run([
            sys.executable, str(VERIFIER), "--receipt", str(receipt),
            "--artifact-dir", str(self.root), "--task-id", "12345",
            "--repository", "owner/project", "--run-id", "67890",
            "--pr-metadata", str(metadata_path),
        ], capture_output=True, text=True)

    def test_claimed_pr_requires_live_github_metadata(self):
        receipt_path = self.make_pr_receipt()
        result = self.verify(receipt_path, self.root)
        self.assertEqual(result.returncode, 5)
        self.assertIn("live GitHub PR metadata", result.stderr)

    def test_open_pr_with_nonempty_patch_verifies(self):
        receipt_path = self.make_pr_receipt()
        metadata = {
            "html_url": "https://github.com/owner/project/pull/42",
            "state": "open",
            "merged": False,
            "draft": False,
            "head": {"ref": "ai-agent/67890"},
        }
        result = self.verify_with_pr_metadata(receipt_path, metadata)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_closed_pr_is_rejected(self):
        receipt_path = self.make_pr_receipt()
        metadata = {
            "html_url": "https://github.com/owner/project/pull/42",
            "state": "closed",
            "merged": False,
            "draft": False,
            "head": {"ref": "ai-agent/67890"},
        }
        result = self.verify_with_pr_metadata(receipt_path, metadata)
        self.assertEqual(result.returncode, 5)
        self.assertIn("not open or merged", result.stderr)

    def test_draft_pr_is_rejected(self):
        receipt_path = self.make_pr_receipt()
        metadata = {
            "html_url": "https://github.com/owner/project/pull/42",
            "state": "open",
            "merged": False,
            "draft": True,
            "head": {"ref": "ai-agent/67890"},
        }
        result = self.verify_with_pr_metadata(receipt_path, metadata)
        self.assertEqual(result.returncode, 5)
        self.assertIn("still a draft", result.stderr)

    def test_wrong_pr_head_branch_is_rejected(self):
        receipt_path = self.make_pr_receipt()
        metadata = {
            "html_url": "https://github.com/owner/project/pull/42",
            "state": "open",
            "merged": False,
            "draft": False,
            "head": {"ref": "main"},
        }
        result = self.verify_with_pr_metadata(receipt_path, metadata)
        self.assertEqual(result.returncode, 5)
        self.assertIn("head branch", result.stderr)

    def test_empty_pr_patch_is_rejected(self):
        receipt_path = self.make_pr_receipt()
        (self.root / "ai-agent-result" / "changes.patch").write_text("")
        metadata = {
            "html_url": "https://github.com/owner/project/pull/42",
            "state": "open",
            "merged": False,
            "draft": False,
            "head": {"ref": "ai-agent/67890"},
        }
        result = self.verify_with_pr_metadata(receipt_path, metadata)
        self.assertEqual(result.returncode, 5)
        self.assertIn("changes.patch", result.stderr)

    def test_wrong_target_run_url_is_rejected(self):
        deliverables = self.root / "deliverables"
        deliverables.mkdir()
        (deliverables / "report.md").write_text("report")
        receipt_path = self.write_receipt()
        receipt = json.loads(receipt_path.read_text())
        receipt["workflow_run_url"] = "https://github.com/owner/other/actions/runs/67890"
        receipt_path.write_text(json.dumps(receipt))
        result = self.verify(receipt_path, self.root)
        self.assertEqual(result.returncode, 5)
        self.assertIn("workflow_run_url", result.stderr)

    def test_empty_deliverable_is_rejected(self):
        deliverables = self.root / "deliverables"
        deliverables.mkdir()
        (deliverables / "empty.md").write_text("")
        receipt_path = self.write_receipt()
        receipt = json.loads(receipt_path.read_text())
        receipt["delivery_status"] = "delivered"
        receipt["deliverable_files"] = ["deliverables/empty.md"]
        receipt_path.write_text(json.dumps(receipt))
        result = self.verify(receipt_path, self.root)
        self.assertEqual(result.returncode, 5)
        self.assertIn("missing, empty", result.stderr)

    def test_deliverable_outside_evidence_directory_is_rejected(self):
        deliverables = self.root / "deliverables"
        deliverables.mkdir()
        (self.root / "README.md").write_text("report")
        receipt_path = self.write_receipt()
        receipt = json.loads(receipt_path.read_text())
        receipt["deliverable_files"] = ["README.md"]
        receipt_path.write_text(json.dumps(receipt))
        result = self.verify(receipt_path, self.root)
        self.assertEqual(result.returncode, 5)
        self.assertIn("outside deliverables", result.stderr)

if __name__ == "__main__":
    unittest.main()
