import json
import tempfile
import unittest
from pathlib import Path

from scripts.route_task import choose_project


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.registry = {
            "projects": [
                {"id": "ai-command-center", "repository": "wjw67510/ai-command-center", "status": "active"},
                {"id": "solana-meme-ai-researcher", "repository": "wjw67510/solana-meme-ai-researcher", "status": "registered"},
                {"id": "rea-lab", "repository": "wjw67510/wjw67510-rea-lab", "status": "registered"},
            ]
        }

    def test_explicit_project_wins(self):
        project, _ = choose_project("write an article about Solana", "rea-lab", "content", self.registry)
        self.assertEqual(project["id"], "rea-lab")

    def test_crypto_domain_routes_to_solana(self):
        project, _ = choose_project("Find very early Solana tokens", "auto-detect", "finance_crypto", self.registry)
        self.assertEqual(project["id"], "solana-meme-ai-researcher")

    def test_reverse_engineering_routes_to_rea(self):
        project, _ = choose_project("分析这个 APK 的 Manifest", "auto-detect", "auto-detect", self.registry)
        self.assertEqual(project["id"], "rea-lab")

    def test_general_task_stays_in_command_center(self):
        project, _ = choose_project("write a useful public account article", "auto-detect", "content", self.registry)
        self.assertEqual(project["id"], "ai-command-center")

    def test_paused_project_is_rejected(self):
        self.registry["projects"][1]["status"] = "paused"
        with self.assertRaises(ValueError):
            choose_project("scan Solana tokens", "solana-meme-ai-researcher", "finance_crypto", self.registry)


if __name__ == "__main__":
    unittest.main()
