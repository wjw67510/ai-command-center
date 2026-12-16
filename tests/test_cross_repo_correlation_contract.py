import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "universal-task-intake.yml"


class CrossRepositoryCorrelationContractTests(unittest.TestCase):
    def test_target_run_match_is_bound_to_task_event_workflow_and_dispatch_time(self):
        source = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn('run.event === "repository_dispatch"', source)
        self.assertIn('run.path === expectedPath', source)
        self.assertIn('run.display_title === expectedTitle', source)
        self.assertIn('Date.parse(run.created_at) >= dispatchedAt - 120000', source)
        self.assertIn('if (matches.length > 1)', source)
        self.assertIn('refusing ambiguous correlation', source)

    def test_dispatch_timestamp_is_passed_to_waiter(self):
        source = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn('core.setOutput("dispatched_at", dispatchedAt)', source)
        self.assertIn('DISPATCHED_AT: ' + ', source)


if __name__ == "__main__":
    unittest.main()
 + '{{ steps.send-task.outputs.dispatched_at }}', source)


if __name__ == "__main__":
    unittest.main()
