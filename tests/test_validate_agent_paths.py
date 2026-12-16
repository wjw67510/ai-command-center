import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / 'scripts' / 'validate_agent_paths.py'

class AgentPathPolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.temp.name)
        subprocess.run(['git', 'init', '-q'], cwd=self.repo, check=True)
        subprocess.run(['git', 'config', 'user.email', 'test@example.invalid'], cwd=self.repo, check=True)
        subprocess.run(['git', 'config', 'user.name', 'Test'], cwd=self.repo, check=True)
        (self.repo / 'scripts').mkdir()
        (self.repo / 'scripts' / 'base.py').write_text('pass\n')
        subprocess.run(['git', 'add', '.'], cwd=self.repo, check=True)
        subprocess.run(['git', 'commit', '-qm', 'base'], cwd=self.repo, check=True)
        self.registry_temp = tempfile.TemporaryDirectory()
        self.registry = pathlib.Path(self.registry_temp.name) / 'projects.json'
        self.registry.write_text(json.dumps({'projects': [{'repository': 'owner/repo', 'agent_write_allowlist': ['scripts/', 'docs/']}]}))
    def tearDown(self):
        self.registry_temp.cleanup()
        self.temp.cleanup()
    def validate(self):
        return subprocess.run([sys.executable, str(VALIDATOR), str(self.registry), 'owner/repo'], cwd=self.repo, capture_output=True, text=True)
    def test_allowed_path_passes(self):
        (self.repo / 'scripts' / 'new.py').write_text('print(1)\n')
        subprocess.run(['git', 'add', '-N', '-A'], cwd=self.repo, check=True)
        self.assertEqual(self.validate().returncode, 0)
    def test_root_file_is_rejected(self):
        (self.repo / 'README.md').write_text('changed\n')
        subprocess.run(['git', 'add', '-N', '-A'], cwd=self.repo, check=True)
        result = self.validate()
        self.assertEqual(result.returncode, 4)
        self.assertIn('README.md', result.stderr)
    def test_unregistered_repository_fails_closed(self):
        result = subprocess.run([sys.executable, str(VALIDATOR), str(self.registry), 'other/repo'], cwd=self.repo, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
    def test_missing_allowlist_fails_closed(self):
        self.registry.write_text(json.dumps({'projects': [{'repository': 'owner/repo'}]}))
        self.assertNotEqual(self.validate().returncode, 0)

    def test_untracked_disallowed_file_is_rejected_without_intent_to_add(self):
        (self.repo / 'README.md').write_text('untracked\\n')
        result = self.validate()
        self.assertEqual(result.returncode, 4)
        self.assertIn('README.md', result.stderr)

    def test_symlink_inside_allowed_directory_is_rejected(self):
        outside = pathlib.Path(self.temp.name) / 'outside'
        outside.mkdir()
        (self.repo / 'docs').mkdir()
        (self.repo / 'docs' / 'alias').symlink_to(outside, target_is_directory=True)
        (outside / 'escape.txt').write_text('outside\\n')
        result = self.validate()
        self.assertEqual(result.returncode, 4)
        self.assertIn('symlink component', result.stderr)

    def test_staged_mode_checks_only_staged_paths(self):
        (self.repo / 'scripts' / 'new.py').write_text('print(2)\\n')
        subprocess.run(['git', 'add', 'scripts/new.py'], cwd=self.repo, check=True)
        result = subprocess.run([sys.executable, str(VALIDATOR), str(self.registry), 'owner/repo', '--staged'], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
if __name__ == '__main__':
    unittest.main()
