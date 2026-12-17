import json
import tempfile
import unittest
from pathlib import Path

from scripts.aggregate_workstream_results import aggregate, render_markdown


class AggregateWorkstreamResultsTests(unittest.TestCase):
    def test_aggregates_verified_and_failed_rows_without_claiming_success(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.json").write_text(json.dumps({
                "task_id": "child-a", "department_id": "research",
                "repository": "owner/research", "status": "verified",
                "target_run_url": "https://github.com/owner/research/actions/runs/1",
            }), encoding="utf-8")
            (root / "b.json").write_text(json.dumps({
                "task_id": "child-b", "department_id": "engineering",
                "repository": "owner/engineering", "status": "failed",
            }), encoding="utf-8")
            report = aggregate(root)
            self.assertEqual(report["overall_status"], "failed")
            self.assertEqual(report["counts"]["verified"], 1)
            self.assertEqual(report["counts"]["failed"], 1)
            self.assertIn("Dispatch acceptance alone is not success", render_markdown(report))

    def test_empty_input_is_incomplete_not_success(self):
        with tempfile.TemporaryDirectory() as temp:
            report = aggregate(Path(temp) / "missing")
            self.assertEqual(report["overall_status"], "incomplete")
            self.assertEqual(report["total"], 0)

    def test_duplicate_task_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            row = {"task_id": "same", "department_id": "d", "repository": "o/r", "status": "verified"}
            (root / "a.json").write_text(json.dumps(row), encoding="utf-8")
            (root / "b.json").write_text(json.dumps(row), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate child task IDs"):
                aggregate(root)

    def test_unknown_status_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            row = {"task_id": "x", "department_id": "d", "repository": "o/r", "status": "success"}
            (root / "x.json").write_text(json.dumps(row), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported"):
                aggregate(root)


if __name__ == "__main__":
    unittest.main()
