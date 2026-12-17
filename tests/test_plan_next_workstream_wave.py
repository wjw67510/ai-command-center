import unittest

from scripts.plan_next_workstream_wave import plan_next_wave


class PlanNextWorkstreamWaveTests(unittest.TestCase):
    def setUp(self):
        self.routes = {
            "parent_task_id": "parent-1",
            "workstreams": [
                {"department_id": "research", "workstream_task_id": "task-r",
                 "idempotency_key": "key-r", "route_status": "routed_not_dispatched",
                 "depends_on_departments": [], "project_id": "p1",
                 "repository": "owner/research", "domain": "research",
                 "required_capabilities": ["research"]},
                {"department_id": "engineering", "workstream_task_id": "task-e",
                 "idempotency_key": "key-e", "route_status": "routed_not_dispatched",
                 "depends_on_departments": ["research"], "project_id": "p2",
                 "repository": "owner/engineering", "domain": "engineering",
                 "required_capabilities": ["coding"]},
                {"department_id": "marketing", "workstream_task_id": "task-m",
                 "idempotency_key": "key-m", "route_status": "routed_not_dispatched",
                 "depends_on_departments": ["engineering"], "project_id": "p3",
                 "repository": "owner/marketing", "domain": "marketing",
                 "required_capabilities": ["content"]},
            ],
        }
        self.plan = {"task_id": "parent-1", "task_goal": "Build an integrated product"}
        self.projects = {"projects": [
            {"id": "p1", "repository": "owner/research", "status": "active"},
            {"id": "p2", "repository": "owner/engineering", "status": "active"},
            {"id": "p3", "repository": "owner/marketing", "status": "active"},
        ]}

    def test_only_verified_dependency_advances_to_next_wave(self):
        result = plan_next_wave(
            self.routes, self.plan, self.projects,
            [{"department_id": "research", "status": "verified"}],
        )
        self.assertEqual([row["department_id"] for row in result["matrix"]], ["engineering"])
        self.assertEqual(result["waiting_on_dependencies"], [
            {"department_id": "marketing", "waiting_on": ["engineering"]}
        ])

    def test_failed_dependency_blocks_downstream(self):
        result = plan_next_wave(
            self.routes, self.plan, self.projects,
            [{"department_id": "research", "status": "failed"}],
        )
        self.assertEqual(result["matrix"], [])
        self.assertEqual(result["blocked"][0]["reason"], "dependency_failed")

    def test_missing_dependency_receipt_means_waiting_not_success(self):
        result = plan_next_wave(self.routes, self.plan, self.projects, [])
        self.assertEqual(result["matrix"], [])
        self.assertEqual(result["waiting_on_dependencies"][0]["waiting_on"], ["research"])

    def test_duplicate_or_unknown_status_outcomes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate outcome"):
            plan_next_wave(self.routes, self.plan, self.projects, [
                {"department_id": "research", "status": "verified"},
                {"department_id": "research", "status": "failed"},
            ])
        with self.assertRaisesRegex(ValueError, "unsupported outcome"):
            plan_next_wave(self.routes, self.plan, self.projects, [
                {"department_id": "research", "status": "success"},
            ])


if __name__ == "__main__":
    unittest.main()
