import json
import tempfile
import unittest
from pathlib import Path

from scripts.write_workstream_result import build_result, write_result


class WriteWorkstreamResultTests(unittest.TestCase):
    def test_verified_requires_both_job_and_receipt_verification(self):
        row = build_result(
            task_id="child-1",
            department_id="research",
            repository="owner/repo",
            verify_outcome="success",
            job_outcome="success",
        )
        self.assertEqual(row["status"], "verified")

    def test_job_success_without_verified_receipt_is_not_success(self):
        row = build_result(
            task_id="child-1",
            department_id="research",
            repository="owner/repo",
            verify_outcome="skipped",
            job_outcome="success",
        )
        self.assertEqual(row["status"], "not_started")

    def test_failed_job_is_recorded_as_failed(self):
        row = build_result(
            task_id="child-1",
            department_id="research",
            repository="owner/repo",
            verify_outcome="",
            job_outcome="failure",
        )
        self.assertEqual(row["status"], "failed")

    def test_write_is_valid_json_with_one_trailing_newline(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "child-1.json"
            row = build_result(
                task_id="child-1",
                department_id="research",
                repository="owner/repo",
                verify_outcome="success",
                job_outcome="success",
            )
            write_result(path, row)
            raw = path.read_text(encoding="utf-8")
            self.assertTrue(raw.endswith("\n"))
            self.assertFalse(raw.endswith("\\n"))
            self.assertEqual(json.loads(raw), row)
            self.assertFalse(path.with_name(path.name + ".tmp").exists())

    def test_invalid_repository_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "owner/name"):
            build_result(
                task_id="child-1",
                department_id="research",
                repository="invalid",
                verify_outcome="",
                job_outcome="failure",
            )


if __name__ == "__main__":
    unittest.main()
