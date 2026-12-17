import unittest
from unittest.mock import patch

from scripts.classify_task import classify


class TaskClassificationTests(unittest.TestCase):
    def setUp(self):
        self.capabilities = {"domains": [
            {"id": "content", "capabilities": ["research", "article", "copywriting"]},
            {"id": "security", "capabilities": ["authorized_static_analysis", "evidence_report"]},
            {"id": "finance_crypto", "capabilities": ["onchain_research", "risk_assessment"]},
        ]}
        self.projects = {"projects": [
            {"id": "ai-command-center", "status": "active"},
            {"id": "solana-meme-ai-researcher", "status": "registered"},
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

    def test_compound_request_preserves_multiple_department_workstreams(self):
        result = classify(
            "研究 Solana 新币，写一篇文章并制作短视频",
            self.capabilities,
            self.departments,
        )
        self.assertEqual(result["domain"], "finance_crypto")
        self.assertTrue(result["coordination_required"])
        self.assertEqual(result["decomposition_status"], "multi_department_plan_only")
        self.assertEqual(
            [item["domain"] for item in result["workstreams"]],
            ["finance_crypto", "video_audio", "content"],
        )
        self.assertEqual(result["workstreams"][0]["role"], "lead")
        self.assertTrue(all(
            item["execution_status"] == "planned_not_executed"
            for item in result["workstreams"]
        ))

    def test_single_domain_request_does_not_create_fake_supporting_departments(self):
        result = classify("写一篇公众号文章", self.capabilities, self.departments)
        self.assertFalse(result["coordination_required"])
        self.assertEqual(len(result["workstreams"]), 1)
        self.assertEqual(result["workstreams"][0]["domain"], "content")

    def test_unknown_task_stays_with_command_office(self):
        result = classify("帮我处理一个暂时说不清的任务", self.capabilities, self.departments)
        self.assertEqual(result["department_id"], "command-office")
        self.assertEqual(result["domain"], "auto-detect")


    def test_semantic_fallback_routes_only_when_enabled_and_confident(self):
        semantic = {
            "domain": "finance_crypto",
            "department_id": "finance-chain-research",
            "project_id": "solana-meme-ai-researcher",
            "confidence": 0.82,
            "reason": "user asks for on-chain token discovery",
        }
        with patch("scripts.llm_classify.classify", return_value=semantic):
            result = classify(
                "找找刚刚冒头的土狗项目",
                self.capabilities,
                self.departments,
                self.projects,
                llm_enabled=True,
            )
        self.assertEqual(result["domain"], "finance_crypto")
        self.assertEqual(result["department_id"], "finance-chain-research")
        self.assertEqual(result["project_id_hint"], "solana-meme-ai-researcher")
        self.assertEqual(result["readiness"], "partial")

    def test_semantic_fallback_low_confidence_keeps_coordinator(self):
        semantic = {
            "domain": "finance_crypto",
            "department_id": "finance-chain-research",
            "project_id": "solana-meme-ai-researcher",
            "confidence": 0.42,
            "reason": "uncertain",
        }
        with patch("scripts.llm_classify.classify", return_value=semantic):
            result = classify(
                "帮我看看那个东西",
                self.capabilities,
                self.departments,
                self.projects,
                llm_enabled=True,
            )
        self.assertEqual(result["department_id"], "command-office")
        self.assertEqual(result["domain"], "auto-detect")

    def test_semantic_failure_falls_back_without_breaking_classification(self):
        with patch("scripts.llm_classify.classify", side_effect=TimeoutError):
            result = classify(
                "帮我看看那个东西",
                self.capabilities,
                self.departments,
                self.projects,
                llm_enabled=True,
            )
        self.assertEqual(result["department_id"], "command-office")
        self.assertIn("unavailable", result["reason"])

    def test_semantic_router_cannot_bypass_deterministic_approval_gate(self):
        semantic = {
            "domain": "content",
            "department_id": "content-publishing",
            "project_id": "ai-command-center",
            "confidence": 0.95,
            "reason": "content request",
        }
        with patch("scripts.llm_classify.classify", return_value=semantic):
            result = classify(
                "post publicly this",
                self.capabilities,
                self.departments,
                self.projects,
                llm_enabled=True,
            )
        self.assertTrue(result["approval_required"])
        self.assertIn("external_publishing", result["approval_gates"])

if __name__ == "__main__":
    unittest.main()
