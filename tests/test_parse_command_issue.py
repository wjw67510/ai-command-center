import unittest

from scripts.parse_command_issue import parse_issue


class CommandIssueParsingTests(unittest.TestCase):
    def setUp(self):
        self.registry = {
            "projects": [
                {"id": "ai-command-center", "repository": "wjw67510/ai-command-center"},
                {"id": "rea-lab", "repository": "wjw67510/wjw67510-rea-lab"},
            ]
        }
        self.capabilities = {"domains": [{"id": "security"}, {"id": "content"}]}

    def test_parses_explicit_project_id_domain_and_goal(self):
        body = """### Target project or repository
rea-lab

### Work domain
security

### Desired result
Analyze this APK safely.

### Expected deliverable
report

### Constraints
Authorized target only.
"""
        result = parse_issue(body, self.registry, self.capabilities)
        self.assertEqual(result["project_id"], "rea-lab")
        self.assertEqual(result["task_domain"], "security")
        self.assertEqual(result["goal"], "Analyze this APK safely.\n\nExpected deliverable: report\nConstraints: Authorized target only.")
        self.assertEqual(result["deliverable_format"], "report")

    def test_maps_repository_to_project_id(self):
        body = """### Target project or repository
wjw67510/wjw67510-rea-lab

### Work domain
auto-detect

### Desired result
Inspect the project.
"""
        result = parse_issue(body, self.registry, self.capabilities)
        self.assertEqual(result["project_id"], "rea-lab")

    def test_unknown_project_is_preserved_for_clear_router_error(self):
        body = """### Target project or repository
missing-project

### Work domain
content

### Desired result
Write an article.
"""
        result = parse_issue(body, self.registry, self.capabilities)
        self.assertEqual(result["project_id"], "missing-project")

    def test_unrecognized_domain_falls_back_to_auto_detect(self):
        body = """### Work domain
not-a-domain

### Desired result
Write an article.
"""
        result = parse_issue(body, self.registry, self.capabilities)
        self.assertEqual(result["task_domain"], "auto-detect")

    def test_image_deliverable_maps_to_image_brief(self):
        body = """### Desired result
Make a cover.

### Expected deliverable
公众号封面图片
"""
        result = parse_issue(body, self.registry, self.capabilities)
        self.assertEqual(result["deliverable_format"], "image-production-brief")


if __name__ == "__main__":
    unittest.main()
