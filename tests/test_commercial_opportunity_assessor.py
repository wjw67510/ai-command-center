import datetime as dt
import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "commercial_opportunity_assessor.py"
SPEC = importlib.util.spec_from_file_location("commercial_opportunity_assessor", SCRIPT)
ASSESSOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ASSESSOR)


class CommercialOpportunityAssessorTests(unittest.TestCase):
    def test_content_tool_maps_to_creator_buyer_hypothesis(self):
        result = ASSESSOR.evaluate_project({
            "name": "video-content-automation", "description": "Local video subtitle and social content workflow",
            "categories": ["media-pipeline"], "stars": 1500, "forks": 120,
            "license": "MIT", "pushed_at": "2026-12-14"
        }, dt.date(2026, 12, 16))
        self.assertIn("创作者", result["buyer_hypothesis"])
        self.assertGreaterEqual(result["commercial_score"], 45)

    def test_unknown_license_creates_blocker(self):
        result = ASSESSOR.evaluate_project({"name": "agent", "description": "automation agent",
            "stars": 200, "forks": 10, "license": "UNCONFIRMED"}, dt.date(2026, 12, 16))
        self.assertTrue(any("许可证未确认" in x for x in result["blockers"]))

    def test_paid_dependency_signal_is_flagged(self):
        result = ASSESSOR.evaluate_project({"name": "monitor", "description": "monitor with hosted API subscription",
            "stars": 300, "forks": 30, "license": "MIT"}, dt.date(2026, 12, 16))
        self.assertTrue(any("付费" in x for x in result["blockers"]))

    def test_never_claims_revenue_or_market_validation(self):
        result = ASSESSOR.evaluate_project({"name": "workflow", "description": "workflow automation",
            "stars": 300, "forks": 30, "license": "MIT"}, dt.date(2026, 12, 16))
        self.assertIsNone(result["revenue"])
        self.assertEqual(result["validation_status"], "hypothesis_only_not_market_validated")
        self.assertIn("至少5个目标客户", result["demand_validation"][0])


if __name__ == "__main__":
    unittest.main()
