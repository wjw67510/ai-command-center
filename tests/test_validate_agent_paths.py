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

if __name__ == '__main__':
    unittest.main()
