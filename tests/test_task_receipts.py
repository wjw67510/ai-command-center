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
            "GITHUB_SHA": "abcdef123456",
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

if __name__ == "__main__":
    unittest.main()
