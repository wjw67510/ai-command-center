import unittest

from scripts.prepare_workstream_dispatch import build_dispatch_matrix


class WorkstreamDispatchPreparationTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"task_id": "parent-1", "task_goal": "Improve the system"}
        self.routes = {
            "parent_task_id": "parent-1",
            "workstreams": [
                {"department_id": "research", "workstream_task_id": "child-a",
                 "idempotency_key": "key-a", "domain": "finance_crypto",
                 "required_capabilities": ["onchain_research"],
                 "project_id": "solana", "repository": "wjw67510/solana-meme-ai-researcher", "route_status": "routed_not_dispatched",
                 "depends_on_departments": []},
                {"department_id": "content", "workstream_task_id": "child-b",
                 "idempotency_key": "key-b", "domain": "content",
                 "required_capabilities": ["article"],
                 "project_id": "center", "repository": "wjw67510/ai-command-center", "route_status": "routed_not_dispatched",
                 "depends_on_departments": ["research"]},
                {"department_id": "unknown", "workstream_task_id": "child-c",
                 "idempotency_key": "key-c", "domain": "iot_robotics",
                 "required_capabilities": ["telemetry"],
                 "project_id": None, "route_status": "blocked",
                 "depends_on_departments": []},
            ],
        }
        self.projects = {"projects": [
            {"id": "solana", "repository": "wjw67510/solana-meme-ai-researcher",
             "status": "registered"},
            {"id": "center", "repository": "wjw67510/ai-command-center",
             "status": "active"},
        ]}

    def test_only_dependency_free_routed_streams_enter_first_wave(self):
        result = build_dispatch_matrix(self.routes, self.plan, self.projects)
        self.assertEqual(result["dispatch_ready_count"], 1)
        self.assertEqual(result["matrix"][0]["task_id"], "child-a")
        self.assertEqual(result["waiting_on_dependencies"][0]["department_id"], "content")
        self.assertEqual(result["blocked"][0]["department_id"], "unknown")
        self.assertFalse(result["dispatch_started"])

    def test_child_prompt_is_scoped_and_does_not_forward_parent_side_effects(self):
        self.plan["task_goal"] = (
            "Improve all projects, publish externally, send messages, spend money, "
            "trade, and deploy to production"
        )
        item = build_dispatch_matrix(self.routes, self.plan, self.projects)["matrix"][0]
        self.assertIn("internal engineering", item["task_goal"])
        self.assertIn("Assigned department: research", item["task_goal"])
        self.assertNotIn("publish externally", item["task_goal"])
        self.assertNotIn("spend money", item["task_goal"])
        self.assertNotIn("trade", item["task_goal"])
        self.assertNotIn("deploy to production", item["task_goal"])

    def test_payload_contains_stable_parent_child_and_idempotency_ids(self):
        item = build_dispatch_matrix(self.routes, self.plan, self.projects)["matrix"][0]
        self.assertEqual(item["parent_task_id"], "parent-1")
        self.assertEqual(item["task_id"], "child-a")
        self.assertEqual(item["idempotency_key"], "key-a")
        self.assertIn("Assigned department: research", item["task_goal"])

    def test_unregistered_or_paused_project_is_not_dispatchable(self):
        self.projects["projects"][0]["status"] = "paused"
        result = build_dispatch_matrix(self.routes, self.plan, self.projects)
        self.assertEqual(result["matrix"], [])
        self.assertEqual(result["blocked"][0]["reason"], ["project_not_executable_in_registry"])

    def test_duplicate_task_ids_are_rejected(self):
        self.routes["workstreams"][1]["workstream_task_id"] = "child-a"
        with self.assertRaisesRegex(ValueError, "duplicate workstream task ID"):
            build_dispatch_matrix(self.routes, self.plan, self.projects)

    def test_route_repository_must_match_live_registry(self):
        self.routes["workstreams"][0]["repository"] = "attacker/other-repo"
        result = build_dispatch_matrix(self.routes, self.plan, self.projects)
        self.assertEqual(result["matrix"], [])
        self.assertIn("route_registry_repository_mismatch", result["blocked"][0]["reason"])

    def test_missing_goal_is_rejected(self):
        self.plan["task_goal"] = " "
        with self.assertRaisesRegex(ValueError, "task_goal"):
            build_dispatch_matrix(self.routes, self.plan, self.projects)


if __name__ == "__main__":
    unittest.main()
