import unittest

from scripts.route_task import choose_project


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.registry = {
            "projects": [
                {
                    "id": "free-ai-video-factory",
                    "repository": "wjw67510/free-ai-video-factory",
                    "status": "paused",
                    "routing_domains": ["video_audio"],
                    "routing_keywords": ["视频工厂", "短视频", "douyin", "hyperframes"],
                    "routing_priority": 85,
                },
                {
                    "id": "qicai-ai-v6-2",
                    "repository": "wjw67510/qicai-ai-v6-2",
                    "status": "paused",
                    "routing_domains": ["web_mobile"],
                    "routing_keywords": ["六合彩", "特码", "特肖", "生肖", "qicai"],
                    "routing_priority": 90,
                },
                {
                    "id": "ai-command-center",
                    "repository": "wjw67510/ai-command-center",
                    "status": "active",
                    "routing_domains": [],
                    "routing_keywords": [],
                    "routing_priority": 0,
                },
                {
                    "id": "solana-meme-ai-researcher",
                    "repository": "wjw67510/solana-meme-ai-researcher",
                    "status": "registered",
                    "routing_domains": ["finance_crypto"],
                    "routing_keywords": ["solana", "金狗", "gmgn", "ave"],
                    "routing_priority": 80,
                },
                {
                    "id": "rea-lab",
                    "repository": "wjw67510/wjw67510-rea-lab",
                    "status": "registered",
                    "routing_domains": ["security", "web_mobile"],
                    "routing_keywords": ["逆向", "apk", "electron", "ghidra"],
                    "routing_priority": 70,
                },
            ]
        }


    def test_video_factory_is_not_routed_until_its_execution_adapter_is_verified(self):
        with self.assertRaisesRegex(ValueError, "Project is not executable"):
            choose_project(
                "Prepare three short videos for Douyin with HyperFrames",
                "auto-detect",
                "video_audio",
                self.registry,
            )

    def test_qicai_lottery_project_stays_blocked_until_source_tree_is_available(self):
        with self.assertRaisesRegex(ValueError, "Project is not executable"):
            choose_project(
                "分析六合彩特码和特肖生肖，生成APK报告",
                "auto-detect",
                "web_mobile",
                self.registry,
            )

    def test_explicit_project_wins(self):
        project, _ = choose_project("write an article about Solana", "rea-lab", "content", self.registry)
        self.assertEqual(project["id"], "rea-lab")

    def test_keyword_routes_to_solana(self):
        project, reason = choose_project("Find very early Solana tokens", "auto-detect", "auto-detect", self.registry)
        self.assertEqual(project["id"], "solana-meme-ai-researcher")
        self.assertIn("solana", reason)

    def test_finance_domain_routes_to_solana(self):
        project, _ = choose_project("研究早期链上项目", "auto-detect", "finance_crypto", self.registry)
        self.assertEqual(project["id"], "solana-meme-ai-researcher")

    def test_reverse_engineering_routes_to_rea(self):
        project, _ = choose_project("分析这个 APK 的 Manifest", "auto-detect", "auto-detect", self.registry)
        self.assertEqual(project["id"], "rea-lab")

    def test_security_domain_routes_to_rea(self):
        project, _ = choose_project("Review a suspicious application", "auto-detect", "security", self.registry)
        self.assertEqual(project["id"], "rea-lab")

    def test_general_task_stays_in_command_center(self):
        project, _ = choose_project("write a useful public account article", "auto-detect", "content", self.registry)
        self.assertEqual(project["id"], "ai-command-center")

    def test_unknown_domain_falls_back_to_coordinator(self):
        project, _ = choose_project("prepare a lesson", "auto-detect", "new-domain", self.registry)
        self.assertEqual(project["id"], "ai-command-center")

    def test_new_registry_project_can_receive_keyword_route(self):
        self.registry["projects"].append({
            "id": "new-research-project",
            "repository": "someone/new-research-project",
            "status": "registered",
            "routing_domains": [],
            "routing_keywords": ["marine robotics"],
            "routing_priority": 90,
        })
        project, _ = choose_project("Research marine robotics", "auto-detect", "auto-detect", self.registry)
        self.assertEqual(project["id"], "new-research-project")

    def test_paused_project_is_rejected(self):
        next(project for project in self.registry["projects"] if project["id"] == "solana-meme-ai-researcher")["status"] = "paused"
        with self.assertRaises(ValueError):
            choose_project("scan Solana tokens", "solana-meme-ai-researcher", "finance_crypto", self.registry)

    def test_unknown_explicit_project_is_rejected(self):
        with self.assertRaises(ValueError):
            choose_project("do something", "not-registered", "auto-detect", self.registry)


if __name__ == "__main__":
    unittest.main()
