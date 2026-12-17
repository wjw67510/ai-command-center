import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_department_plan import build_plan, render_markdown, main


class DepartmentPlanTests(unittest.TestCase):
    def setUp(self):
        self.streams = [
            {"domain": "finance_crypto", "department_id": "finance-chain-research",
             "role": "lead", "execution_status": "planned_not_executed",
             "required_capabilities": ["onchain_research"]},
            {"domain": "content", "department_id": "content-publishing",
             "role": "supporting", "execution_status": "planned_not_executed",
             "required_capabilities": ["article"]},
        ]

    def test_builds_explicit_plan_only_status(self):
        plan = build_plan("123", "research and write", "finance_crypto", self.streams)
        self.assertEqual(plan["coordination_status"], "plan_created_execution_not_started")
        self.assertEqual(len(plan["workstreams"]), 2)

    def test_rejects_single_workstream(self):
        with self.assertRaisesRegex(ValueError, "at least two"):
            build_plan("123", "goal", "finance_crypto", self.streams[:1])

    def test_rejects_execution_claim(self):
        bad = [dict(item) for item in self.streams]
        bad[1]["execution_status"] = "completed"
        with self.assertRaisesRegex(ValueError, "cannot claim execution"):
            build_plan("123", "goal", "finance_crypto", bad)

    def test_rejects_duplicate_workstream(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            build_plan("123", "goal", "finance_crypto", [self.streams[0], dict(self.streams[0])])

    def test_requires_lead_role(self):
        bad = [dict(item) for item in self.streams]
        bad[0]["role"] = "supporting"
        with self.assertRaisesRegex(ValueError, "lead workstream"):
            build_plan("123", "goal", "finance_crypto", bad)

    def test_markdown_discloses_execution_boundary(self):
        plan = build_plan("123", "research and write", "finance_crypto", self.streams)
        rendered = render_markdown(plan)
        self.assertIn("no department execution has started", rendered)
        self.assertIn("not evidence of agent execution", rendered)

    def test_cli_writes_valid_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as directory:
            import sys
            argv = ["build_department_plan.py", "--task-id", "123",
                    "--task-goal", "research and write", "--lead-domain", "finance_crypto",
                    "--workstreams-json", json.dumps(self.streams), "--output-dir", directory]
            old = sys.argv
            try:
                sys.argv = argv
                self.assertEqual(main(), 0)
            finally:
                sys.argv = old
            saved = json.loads((Path(directory) / "plan.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["task_id"], "123")
            self.assertTrue((Path(directory) / "PLAN.md").is_file())


if __name__ == "__main__":
    unittest.main()
