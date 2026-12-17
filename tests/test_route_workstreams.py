import unittest

from scripts.route_workstreams import build_routes


class WorkstreamRoutingTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "task_id": "parent-123",
            "workstreams": [
                {"department_id": "finance", "domain": "finance_crypto", "role": "lead",
                 "required_capabilities": ["onchain_research"]},
                {"department_id": "security", "domain": "security", "role": "supporting",
                 "required_capabilities": ["evidence_report"]},
                {"department_id": "content", "domain": "content", "role": "supporting",
                 "required_capabilities": ["article"]},
            ],
        }
        self.projects = {"projects": [
            {"id": "ai-command-center", "repository": "wjw67510/ai-command-center",
             "status": "active", "domains": ["content", "finance_crypto", "security"],
             "routing_domains": [], "routing_priority": 0},
            {"id": "solana", "repository": "wjw67510/solana-meme-ai-researcher",
             "status": "registered", "domains": ["finance_crypto"],
             "routing_domains": ["finance_crypto"], "routing_priority": 80},
            {"id": "rea", "repository": "wjw67510/rea-lab",
             "status": "registered", "domains": ["security"],
             "routing_domains": ["security"], "routing_priority": 70},
        ]}
        self.capabilities = {"domains": [
            {"id": "finance_crypto", "capabilities": ["onchain_research", "risk_assessment"]},
            {"id": "security", "capabilities": ["evidence_report", "authorized_static_analysis"]},
            {"id": "content", "capabilities": ["article", "research"]},
        ]}

    def test_routes_each_workstream_to_best_registered_project(self):
        result = build_routes(self.plan, self.projects, self.capabilities)
        self.assertEqual([x["project_id"] for x in result["workstreams"]],
                         ["solana", "rea", "ai-command-center"])
        self.assertEqual(result["routed_count"], 3)

    def test_ids_are_stable_when_unrelated_workstream_order_changes(self):
        first = build_routes(self.plan, self.projects, self.capabilities)
        reordered = dict(self.plan)
        reordered["workstreams"] = list(reversed(self.plan["workstreams"]))
        second = build_routes(reordered, self.projects, self.capabilities)
        first_ids = {x["department_id"]: x["workstream_task_id"] for x in first["workstreams"]}
        second_ids = {x["department_id"]: x["workstream_task_id"] for x in second["workstreams"]}
        self.assertEqual(first_ids, second_ids)
        self.assertEqual(len({x["idempotency_key"] for x in first["workstreams"]}), 3)

    def test_dependency_order_is_topological(self):
        self.plan["workstreams"][1]["depends_on"] = ["finance"]
        self.plan["workstreams"][2]["depends_on"] = ["security"]
        result = build_routes(self.plan, self.projects, self.capabilities)
        self.assertEqual(result["execution_order"], ["finance", "security", "content"])
        security = next(x for x in result["workstreams"] if x["department_id"] == "security")
        self.assertEqual(security["depends_on_departments"], ["finance"])

    def test_unknown_dependency_is_rejected(self):
        self.plan["workstreams"][0]["depends_on"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "unknown dependencies"):
            build_routes(self.plan, self.projects, self.capabilities)

    def test_dependency_cycle_is_rejected(self):
        self.plan["workstreams"][0]["depends_on"] = ["security"]
        self.plan["workstreams"][1]["depends_on"] = ["finance"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            build_routes(self.plan, self.projects, self.capabilities)

    def test_unknown_capability_blocks_route(self):
        self.plan["workstreams"][0]["required_capabilities"] = ["wallet_signing"]
        row = build_routes(self.plan, self.projects, self.capabilities)["workstreams"][0]
        self.assertEqual(row["route_status"], "blocked")
        self.assertIn("unknown_required_capabilities:wallet_signing", row["blockers"])

    def test_no_project_for_domain_is_blocked(self):
        self.plan["workstreams"][0]["domain"] = "iot_robotics"
        row = build_routes(self.plan, self.projects, self.capabilities)["workstreams"][0]
        self.assertEqual(row["route_status"], "blocked")
        self.assertIn("no_registered_project_for_domain", row["blockers"])

    def test_never_claims_dispatch_or_execution(self):
        result = build_routes(self.plan, self.projects, self.capabilities)
        self.assertFalse(result["execution_started"])
        for row in result["workstreams"]:
            self.assertEqual(row["dispatch_status"], "not_attempted")
            self.assertEqual(row["execution_status"], "not_started")
            self.assertIsNone(row["evidence"])

    def test_rejects_duplicate_department_domain(self):
        self.plan["workstreams"].append(dict(self.plan["workstreams"][0]))
        with self.assertRaisesRegex(ValueError, "unique"):
            build_routes(self.plan, self.projects, self.capabilities)


if __name__ == "__main__":
    unittest.main()
