import unittest

from scripts.build_execution_manifest import build_manifest, render_markdown


class ExecutionManifestTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"task_id": "123", "workstreams": [
            {"department_id": "content-publishing", "domain": "content",
             "required_capabilities": ["article"]},
            {"department_id": "missing", "domain": "content",
             "required_capabilities": ["not-a-capability"]},
        ]}
        self.departments = {"departments": [
            {"id": "content-publishing", "domains": ["content"], "status": "partial"}
        ]}
        self.capabilities = {"domains": [
            {"id": "content", "capabilities": ["article", "research"]}
        ]}

    def test_never_claims_execution_or_infers_adapter_coverage(self):
        result = build_manifest(self.plan, self.departments, self.capabilities)
        self.assertFalse(result["execution_started"])
        self.assertEqual(result["workstreams"][0]["execution_status"], "not_started")
        self.assertEqual(result["workstreams"][0]["readiness"], "adapter_mapping_required")
        self.assertIn("exact_adapter_binding_not_yet_verified",
                      result["workstreams"][0]["blockers"])

    def test_unknown_department_and_capability_are_blocked(self):
        result = build_manifest(self.plan, self.departments, self.capabilities)
        row = result["workstreams"][1]
        self.assertEqual(row["readiness"], "blocked")
        self.assertIn("department_not_registered", row["blockers"])
        self.assertIn("unknown_capabilities:not-a-capability", row["blockers"])

    def test_domain_mismatch_is_blocked(self):
        plan = {"task_id": "x", "workstreams": [
            {"department_id": "content-publishing", "domain": "finance_crypto",
             "required_capabilities": ["market_research"]}
        ]}
        result = build_manifest(plan, self.departments, self.capabilities)
        self.assertIn("department_domain_mismatch", result["workstreams"][0]["blockers"])

    def test_report_discloses_no_execution(self):
        result = build_manifest(self.plan, self.departments, self.capabilities)
        report = render_markdown(result)
        self.assertIn("Execution started: no", report)
        self.assertIn("exact_adapter_binding_not_yet_verified", report)


if __name__ == "__main__":
    unittest.main()
