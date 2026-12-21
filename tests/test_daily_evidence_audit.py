import unittest
from scripts.daily_evidence_audit import build_report, classify, render_markdown

class DailyEvidenceAuditTests(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(classify({"status":"in_progress"}), "in_progress")
        self.assertEqual(classify({"status":"completed","conclusion":"success"}), "success")
        self.assertEqual(classify({"status":"completed","conclusion":"failure"}), "failure")
        self.assertEqual(classify({"status":"completed","conclusion":"cancelled"}), "cancelled")

    def test_paused_project_is_not_reported_as_healthy(self):
        project = {"id":"paused","repository":"owner/repo","status":"paused","domains":["video"]}
        report = build_report([project], "unused", "2026-12-20T00:00:00+00:00")
        self.assertEqual(report["projects"][0]["check_status"], "paused")
        self.assertEqual(report["summary"]["status_counts"], {"paused":1})

    def test_report_has_run_link_and_completion_caveat(self):
        report = {"generated_at":"2026-12-20T00:00:00+00:00",
          "summary":{"project_count":1,"status_counts":{"success":1}},
          "projects":[{"repository":"owner/repo","registry_status":"active","check_status":"success",
            "latest_runs":[{"id":123,"url":"https://github.com/owner/repo/actions/runs/123","name":"CI","conclusion":"success"}],
            "latest_artifacts":[{"name":"report"}]}]}
        rendered = render_markdown(report)
        self.assertIn("does not prove the capability is complete", rendered)
        self.assertIn("[#123]", rendered)
        self.assertIn("report", rendered)

if __name__ == "__main__":
    unittest.main()
