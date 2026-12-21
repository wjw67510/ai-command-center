import datetime as dt
import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "open_source_radar.py"
SPEC = importlib.util.spec_from_file_location("open_source_radar", SCRIPT)
RADAR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RADAR)


class OpenSourceRadarTests(unittest.TestCase):
    def test_recent_permissively_licensed_project_scores_higher(self):
        today = dt.date(2026, 12, 15)
        strong = {
            "stargazers_count": 1200,
            "pushed_at": "2026-12-10T00:00:00Z",
            "license": {"spdx_id": "MIT"},
            "topics": ["automation", "agent"],
            "description": "Useful project",
            "archived": False,
            "disabled": False,
            "fork": False
        }
        weak = {
            "stargazers_count": 1200,
            "pushed_at": "2026-06-01T00:00:00Z",
            "license": None,
            "topics": [],
            "description": "",
            "archived": False,
            "disabled": False,
            "fork": False
        }
        self.assertGreater(RADAR.score(strong, today)[0], RADAR.score(weak, today)[0])

    def test_archived_repository_is_excluded_by_score(self):
        repo = {
            "stargazers_count": 5000,
            "pushed_at": "2026-12-10T00:00:00Z",
            "license": {"spdx_id": "MIT"},
            "topics": ["agent"],
            "description": "Archived",
            "archived": True,
            "disabled": False,
            "fork": False
        }
        self.assertLess(RADAR.score(repo, dt.date(2026, 12, 15))[0], 0)

    def test_license_unknown_is_not_marked_compatible(self):
        repo = {
            "stargazers_count": 100,
            "pushed_at": "2026-12-10T00:00:00Z",
            "license": None,
            "topics": [],
            "description": "Unknown license",
            "archived": False,
            "disabled": False,
            "fork": False
        }
        value, reasons = RADAR.score(repo, dt.date(2026, 12, 15))
        self.assertGreater(value, 0)
        self.assertTrue(any("许可证未确认" in reason for reason in reasons))

    def test_searches_cover_new_domestic_publishing_and_media_gaps(self):
        gap_ids = {gap_id for _, _, gap_id in RADAR.SEARCHES}
        self.assertTrue({
            "china-social-publishing",
            "local-video-rendering",
            "free-local-tts",
            "small-business-demand"
        }.issubset(gap_ids))

    def test_search_gap_ids_are_unique(self):
        gap_ids = [gap_id for _, _, gap_id in RADAR.SEARCHES]
        self.assertEqual(len(gap_ids), len(set(gap_ids)))


if __name__ == "__main__":
    unittest.main()
