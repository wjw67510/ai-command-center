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

    def verify(self, receipt, artifact_dir, metadata=None):
        args = [
            sys.executable, str(VERIFIER), "--receipt", str(receipt),
            "--artifact-dir", str(artifact_dir), "--task-id", "12345",
            "--repository", "owner/project", "--run-id", "67890",
        ]
        if metadata is not None:
            metadata_path = self.root / "pr-metadata.json"
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            args.extend(["--pr-metadata", str(metadata_path)])
        return subprocess.run(args, capture_output=True, text=True)

    def test_deliverable_is_recorded_and_verifies_without_pr(self):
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

    def make_pr_receipt(self):
        (self.root / "ai-agent-result").mkdir()
        (self.root / "ai-agent-result" / "changes.patch").write_text("diff --git a/docs/a b/docs/a\\n")
        receipt_path = self.write_receipt()
        receipt = json.loads(receipt_path.read_text())
        receipt["pull_request_url"] = "https://github.com/owner/project/pull/42"
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        return receipt_path

    def valid_pr_metadata(self):
        return {
            "url": "https://github.com/owner/project/pull/42",
            "state": "OPEN",
            "headRefName": "ai-agent/67890",
            "isDraft": False,
        }

    def test_claimed_pr_requires_live_github_metadata(self):
        receipt_path = self.make_pr_receipt()
        result = self.verify(receipt_path, self.root)
        self.assertEqual(result.returncode, 5)
        self.assertIn("live GitHub PR metadata", result.stderr)

    def test_existing_open_pr_and_nonempty_patch_verify(self):
        receipt_path = self.make_pr_receipt()
        result = self.verify(receipt_path, self.root, self.valid_pr_metadata())
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_github_rest_pull_request_payload_is_accepted(self):
        receipt_path = self.make_pr_receipt()
        metadata = {
            "html_url": "https://github.com/owner/project/pull/42",
            "state": "open",
            "merged": False,
            "draft": False,
            "head": {"ref": "ai-agent/67890"},
        }
        result = self.verify(receipt_path, self.root, metadata)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_closed_pr_is_rejected(self):
        receipt_path = self.make_pr_receipt()
        metadata = self.valid_pr_metadata()
        metadata["state"] = "CLOSED"
        result = self.verify(receipt_path, self.root, metadata)
        self.assertEqual(result.returncode, 5)
        self.assertIn("not open or merged", result.stderr)

    def test_pr_metadata_must_match_receipt_and_agent_branch(self):
        receipt_path = self.make_pr_receipt()
        metadata = self.valid_pr_metadata()
        metadata["headRefName"] = "main"
        result = self.verify(receipt_path, self.root, metadata)
        self.assertEqual(result.returncode, 5)
        self.assertIn("head branch", result.stderr)

    def test_empty_patch_cannot_back_a_pr_claim(self):
        receipt_path = self.make_pr_receipt()
        (self.root / "ai-agent-result" / "changes.patch").write_text("")
        result = self.verify(receipt_path, self.root, self.valid_pr_metadata())
        self.assertEqual(result.returncode, 5)
        self.assertIn("non-empty patch", result.stderr)


if __name__ == "__main__":
    unittest.main()
