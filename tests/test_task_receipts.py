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
        (deliverables / "report.md").write_text("# Evidence\\n")
        receipt_path = self.write_receipt()
        receipt = json.loads(receipt_path.read_text())
        self.assertEqual(receipt["delivery_status"], "delivered")
        self.assertEqual(receipt["deliverable_files"], ["deliverables/report.md"])
        result = self.verify(receipt_path, self.root)
        self.assertEqual(result.returncode, 0, result.stderr)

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
        receipt = json.loads(receipt_path.read_text())
        receipt["delivery_status"] = "delivered"
        receipt["deliverable_files"] = ["deliverables/empty.md"]
        receipt_path.write_text(json.dumps(receipt))
        result = self.verify(receipt_path, self.root)
        self.assertEqual(result.returncode, 5)
        self.assertIn("missing, empty", result.stderr)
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
