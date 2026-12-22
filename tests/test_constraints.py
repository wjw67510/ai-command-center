import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from load_constraints import (  # noqa: E402
    APPROVAL_RULES, HARD_CONSTRAINTS, assert_constraint, constitution_digest, constraints_block,
    load_summary, requires_approval, verify_constraints_block, ConstraintViolation,
)

WRITER = SCRIPTS / "write_task_receipt.py"
VERIFIER = SCRIPTS / "verify_task_receipt.py"


class ConstitutionTests(unittest.TestCase):
    def test_digest_is_stable(self):
        self.assertEqual(constitution_digest(), constitution_digest())

    def test_assert_constraint_fails_closed(self):
        assert_constraint(True, "ok")
        with self.assertRaises(ConstraintViolation):
            assert_constraint(False, "blocked")

    def test_approval_gates_and_negation(self):
        for phrase in ("发布到公众号", "send email", "充值", "trade token", "生产部署", "删除数据", "grant access"):
            needed, gates = requires_approval(phrase)
            self.assertTrue(needed, phrase)
            self.assertTrue(gates)
        for phrase in (
            "仅起草公众号文章", "只做研究，不交易", "只做本地测试，不部署",
            "写一份猫咪报告", "起草一篇公众号文章，不要发布",
            "不要发布，也不要发邮件", "不要交易，只做研究",
        ):
            needed, gates = requires_approval(phrase)
            self.assertFalse(needed, phrase)
            self.assertEqual(gates, [])

    def test_negation_cannot_cancel_a_separate_affirmative_action(self):
        for phrase, expected_gate in (
            ("不要发布，但还是发布到公众号", "external_publishing"),
            ("don't publish this, but publish this publicly", "external_publishing"),
            ("只做研究，但买入这个代币", "trading_or_wallet_signing"),
            ("不要发送消息，但给客户发邮件", "sending_messages"),
            ("不购买旧方案，购买付费订阅", "spending_money"),
            ("不要部署，但部署到生产环境", "production_deployment"),
        ):
            needed, gates = requires_approval(phrase)
            self.assertTrue(needed, phrase)
            self.assertIn(expected_gate, gates)

    def test_broad_negative_safety_language_does_not_trigger_approval(self):
        for phrase in (
            "Never send Telegram messages, trade, deploy to production, or change permissions.",
            "Inspect the workflow only; never trade or deploy.",
        ):
            needed, gates = requires_approval(phrase)
            self.assertFalse(needed, (phrase, gates))

    def test_positive_action_after_negation_still_requires_approval(self):
        needed, gates = requires_approval("Never trade; execute a trade now.")
        self.assertTrue(needed)
        self.assertIn("trading_or_wallet_signing", gates)

    def test_receipt_block_round_trip_and_tampering(self):
        block = constraints_block()
        self.assertEqual(block["hard_constraints"], list(HARD_CONSTRAINTS))
        self.assertEqual(verify_constraints_block(block), [])
        block["no_auto_merge"] = False
        self.assertTrue(verify_constraints_block(block))
        block = constraints_block()
        block["digest"] = "tampered"
        self.assertTrue(verify_constraints_block(block))

    def test_summary_contains_digest_and_gates(self):
        summary = load_summary()
        self.assertIn(constitution_digest(), summary)
        self.assertIn("Human approval gates", summary)


class ReceiptIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.env = os.environ.copy()
        self.env.update({
            "TASK_ID": "123", "TASK_MODE": "ai-agent", "TASK_GOAL": "Create a report",
            "JOB_STATUS": "success", "GITHUB_REPOSITORY": "owner/project",
            "GITHUB_RUN_ID": "456", "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_SHA": "a" * 40,
        })
        (self.root / "deliverables").mkdir()
        (self.root / "deliverables" / "report.md").write_text("# Report\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def write_receipt(self):
        subprocess.run([sys.executable, str(WRITER)], cwd=self.root, env=self.env, check=True)
        return self.root / "command-center-receipt" / "receipt.json"

    def verify(self, path, strict=True):
        args = [
            sys.executable, str(VERIFIER), "--receipt", str(path),
            "--artifact-dir", str(self.root), "--task-id", "123",
            "--repository", "owner/project", "--run-id", "456",
        ]
        if strict:
            args.append("--require-constraints")
        return subprocess.run(args, cwd=self.root, capture_output=True, text=True)

    def test_writer_embeds_policy_and_verifier_accepts(self):
        path = self.write_receipt()
        receipt = json.loads(path.read_text(encoding="utf-8"))
        self.assertIn("constraints", receipt)
        self.assertEqual(verify_constraints_block(receipt["constraints"]), [])
        result = self.verify(path)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_strict_verifier_rejects_missing_policy(self):
        path = self.write_receipt()
        receipt = json.loads(path.read_text(encoding="utf-8"))
        receipt.pop("constraints")
        path.write_text(json.dumps(receipt), encoding="utf-8")
        result = self.verify(path)
        self.assertEqual(result.returncode, 5)
        self.assertIn("constraints", result.stderr)

    def test_verifier_rejects_tampered_policy(self):
        path = self.write_receipt()
        receipt = json.loads(path.read_text(encoding="utf-8"))
        receipt["constraints"]["digest"] = "tampered"
        path.write_text(json.dumps(receipt), encoding="utf-8")
        result = self.verify(path)
        self.assertEqual(result.returncode, 5)
        self.assertIn("digest", result.stderr)


    def test_department_registry_preserves_one_headquarters_and_approval_categories(self):
        registry = json.loads((ROOT / "config" / "departments.json").read_text(encoding="utf-8"))
        architecture = registry["architecture"]
        self.assertEqual(architecture["default_repository"], "wjw67510/ai-command-center")
        self.assertFalse(architecture["departments_are_separate_repositories"])
        required = {
            "external_publishing", "sending_messages", "spending_money",
            "trading_or_wallet_signing", "production_deployment",
            "deleting_or_overwriting_user_data", "granting_permissions",
            "creating_or_rotating_secrets",
        }
        self.assertTrue(required.issubset(set(registry["approval_required_for"])))
        gate_categories = set(APPROVAL_RULES)
        self.assertTrue({
            "external_publishing", "sending_messages", "spending_money",
            "trading_or_wallet_signing", "production_deployment",
            "deleting_or_overwriting_user_data",
            "granting_permissions_or_storing_new_secrets",
        }.issubset(gate_categories))
        self.assertEqual(
            len([d for d in registry["departments"] if d["id"] == "command-office"]), 1
        )

    def test_workflows_hold_approval_gated_tasks_before_execution(self):
        intake = (ROOT / ".github" / "workflows" / "universal-task-intake.yml").read_text(encoding="utf-8")
        self.assertIn("approval-hold:", intake)
        self.assertIn("if: needs.route.outputs.approval_required == 'true'", intake)
        self.assertIn("needs.route.outputs.approval_required != 'true'", intake)
        self.assertIn("dispatch_required == 'true' && needs.route.outputs.approval_required != 'true'", intake)
        executor = (ROOT / ".github" / "workflows" / "project-executor.yml").read_text(encoding="utf-8")
        self.assertIn("Do not publish externally, send messages, spend money, trade, deploy to production", executor)
        self.assertIn("Never modify GitHub Actions workflows", executor)
        self.assertIn("Enforce central approval gates before any execution", executor)
        self.assertIn("from load_constraints import requires_approval", executor)
        self.assertIn("raise SystemExit(78)", executor)

    def test_no_workflow_contains_an_auto_merge_command(self):
        workflow_dir = ROOT / ".github" / "workflows"
        forbidden = ("gh pr merge", "enablepullrequestautomerge", "auto-merge-action")
        for path in workflow_dir.glob("*.y*ml"):
            content = path.read_text(encoding="utf-8").casefold()
            for token in forbidden:
                self.assertNotIn(token, content, f"{path} contains {token}")


if __name__ == "__main__":
    unittest.main()
