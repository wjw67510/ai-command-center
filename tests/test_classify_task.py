import unittest

from scripts.classify_task import classify


class TaskClassificationTests(unittest.TestCase):
    def setUp(self):
        self.capabilities = {"domains": [
            {"id": "content", "capabilities": ["research", "article", "copywriting"]},
            {"id": "security", "capabilities": ["authorized_static_analysis", "evidence_report"]},
            {"id": "finance_crypto", "capabilities": ["onchain_research", "risk_assessment"]},
        ]}
        self.departments = {"departments": [
            {"id": "command-office", "name": "总指挥办公室"},
            {"id": "content-publishing", "name": "内容宣传部"},
            {"id": "cybersecurity-audit", "name": "安全审计与逆向部"},
            {"id": "finance-chain-research", "name": "金融与链上研究部"},
        ]}

    def test_chinese_content_routes_to_content_department(self):
        result = classify("写一篇公众号文章", self.capabilities, self.departments)
        self.assertEqual(result["domain"], "content")
        self.assertEqual(result["department_id"], "content-publishing")

    def test_reverse_engineering_routes_to_security(self):
        result = classify("分析这个 APK 的 Manifest 并做安全审计", self.capabilities, self.departments)
        self.assertEqual(result["domain"], "security")
        self.assertEqual(result["department_id"], "cybersecurity-audit")

    def test_crypto_research_routes_to_finance(self):
        result = classify("研究 Solana 新币和链上钱包", self.capabilities, self.departments)
        self.assertEqual(result["domain"], "finance_crypto")

    def test_publication_requires_approval(self):
        result = classify("写好文章并发布到公众号", self.capabilities, self.departments)
        self.assertTrue(result["approval_required"])
        self.assertIn("external_publishing", result["approval_gates"])
        self.assertEqual(result["execution_policy"], "hold_for_explicit_approval")

    def test_drafting_without_external_action_does_not_require_approval(self):
        result = classify("起草一篇公众号文章，不要发布", self.capabilities, self.departments)
        self.assertFalse(result["approval_required"])

    def test_unknown_task_stays_with_command_office(self):
        result = classify("帮我处理一个暂时说不清的任务", self.capabilities, self.departments)
        self.assertEqual(result["department_id"], "command-office")
        self.assertEqual(result["domain"], "auto-detect")


if __name__ == "__main__":
    unittest.main()
