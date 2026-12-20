import tempfile
import unittest
from pathlib import Path

from scripts.select_agent_context import select_agent_context


class SelectAgentContextTests(unittest.TestCase):
    def test_domain_context_respects_allowlist_and_protected_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            files = {
                "README.md": "# Central command center",
                "CONSTRAINTS.md": "# Free first",
                "config/projects.json": "{}",
                "docs/CONTENT_DEPARTMENT_EXECUTION.md": "# Content publishing",
                "docs/MULTI_DEPARTMENT_EXECUTION_READINESS.md": "# Execution readiness",
                "docs/oversized-context.md": "x" * (20 * 1024),
                "scripts/classify_task.py": "def classify(): pass",
                "scripts/validate_agent_paths.py": "protected = True",
                ".github/workflows/ci.yml": "name: protected",
                "data/snapshots.jsonl": "{}",
            }
            for name, content in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")

            registry = {
                "projects": [{
                    "repository": "owner/command-center",
                    "agent_write_allowlist": ["scripts/", "docs/", "deliverables/"],
                }]
            }
            editable, readonly = select_agent_context(
                registry,
                "owner/command-center",
                list(files),
                root,
                "content",
                "content-publishing",
                "Prepare useful publishing assets",
                "task-123",
            )

            self.assertEqual(editable[0], "deliverables/agent-task-task-123.md")
            self.assertIn("docs/CONTENT_DEPARTMENT_EXECUTION.md", editable)
            self.assertNotIn("scripts/validate_agent_paths.py", editable)
            self.assertNotIn(".github/workflows/ci.yml", editable + readonly)
            self.assertNotIn("data/snapshots.jsonl", editable + readonly)
            self.assertNotIn("docs/oversized-context.md", editable + readonly)
            self.assertIn("README.md", readonly)
            self.assertIn("config/projects.json", readonly)

    def test_unregistered_repository_and_empty_allowlist_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaises(ValueError):
                select_agent_context({"projects": []}, "owner/unknown", [], root, "software", "", "", "x")
            with self.assertRaises(ValueError):
                select_agent_context(
                    {"projects": [{"repository": "owner/repo", "agent_write_allowlist": []}]},
                    "owner/repo",
                    [],
                    root,
                    "software",
                    "",
                    "",
                    "x",
                )


if __name__ == "__main__":
    unittest.main()
