import datetime as dt
import importlib.util
import pathlib
import unittest
from unittest import mock
import urllib.error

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

    def test_policy_keeps_small_active_projects_discoverable(self):
        self.assertEqual(RADAR.CONFIG["default_policy"]["minimum_stars"], 10)
        self.assertEqual(RADAR.CONFIG["default_policy"]["recent_push_days"], 180)

    def test_capability_search_queries_are_broad_enough_for_repository_search(self):
        self.assertTrue(RADAR.SEARCHES)
        self.assertTrue(all(1 <= len(query.split()) <= 4 for _, query, _ in RADAR.SEARCHES))

    def test_search_gap_ids_are_unique(self):
        gap_ids = [gap_id for _, _, gap_id in RADAR.SEARCHES]
        self.assertEqual(len(gap_ids), len(set(gap_ids)))

    def test_partial_search_failure_is_reported_not_hidden(self):
        repo = {
            "full_name": "example/useful",
            "html_url": "https://github.com/example/useful",
            "description": "Useful project",
            "language": "Python",
            "stargazers_count": 500,
            "forks_count": 10,
            "pushed_at": "2026-12-20T00:00:00Z",
            "license": {"spdx_id": "MIT"},
            "topics": ["automation"],
            "archived": False,
            "disabled": False,
            "fork": False
        }
        with mock.patch.object(RADAR, "SEARCHES", [
            ("First", "query one", "first"),
            ("Second", "query two", "second")
        ]), mock.patch.object(RADAR, "request_json", side_effect=[
            {"items": [repo]},
            urllib.error.URLError("temporary API outage")
        ]), mock.patch.object(RADAR.time, "sleep"):
            projects, stats = RADAR.discover("test-token")
        self.assertEqual(len(projects), 1)
        self.assertEqual(stats["succeeded_searches"], 1)
        self.assertEqual(stats["failed_searches"], 1)
        self.assertEqual(stats["failures"][0]["gap_id"], "second")

    def test_all_failed_searches_are_counted(self):
        with mock.patch.object(RADAR, "SEARCHES", [
            ("First", "query one", "first"),
            ("Second", "query two", "second")
        ]), mock.patch.object(RADAR, "request_json", side_effect=urllib.error.URLError("offline")), mock.patch.object(RADAR.time, "sleep"):
            projects, stats = RADAR.discover("")
        self.assertEqual(projects, [])
        self.assertEqual(stats["succeeded_searches"], 0)
        self.assertEqual(stats["failed_searches"], 2)
        self.assertEqual(len(stats["failures"]), 2)

    def test_request_json_retries_rate_limit_then_succeeds(self):
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = b'{"items": []}'
        rate_limit = urllib.error.HTTPError(
            "https://api.github.com/search/repositories", 429, "rate limited",
            {"Retry-After": "1"}, None
        )
        with mock.patch.object(RADAR.urllib.request, "urlopen", side_effect=[rate_limit, response]), mock.patch.object(RADAR.time, "sleep") as sleep:
            payload = RADAR.request_json("https://api.github.com/search/repositories", "", max_attempts=2)
        self.assertEqual(payload, {"items": []})
        self.assertEqual(sleep.call_count, 1)
        sleep.assert_called_with(1)

    def test_request_json_does_not_retry_client_errors(self):
        bad_request = urllib.error.HTTPError(
            "https://api.github.com/search/repositories", 400, "bad request", {}, None
        )
        with mock.patch.object(RADAR.urllib.request, "urlopen", side_effect=bad_request) as urlopen, mock.patch.object(RADAR.time, "sleep") as sleep:
            with self.assertRaises(urllib.error.HTTPError):
                RADAR.request_json("https://api.github.com/search/repositories", "", max_attempts=4)
        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()


REGISTRY_SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "register_open_source_candidates.py"
REGISTRY_SPEC = importlib.util.spec_from_file_location("register_open_source_candidates", REGISTRY_SCRIPT)
REGISTRY = importlib.util.module_from_spec(REGISTRY_SPEC)
REGISTRY_SPEC.loader.exec_module(REGISTRY)


class CandidateRegistryTests(unittest.TestCase):
    def test_registry_deduplicates_candidates_and_preserves_review_decisions(self):
        existing = {
            "candidates": [{
                "name": "example/tool",
                "first_seen": "2026-12-01",
                "last_seen": "2026-12-10",
                "review_status": "approved_for_trial",
                "integration_status": "not_integrated",
                "execution_status": "not_run"
            }]
        }
        discovery = {"projects": [{
            "name": "example/tool",
            "url": "https://github.com/example/tool",
            "stars": 120,
            "forks": 4,
            "license": "MIT",
            "score": 72.5,
            "categories": ["Agents"],
            "capability_gaps": ["planning-dag"]
        }]}
        result = REGISTRY.merge_candidates(discovery, existing, today="2026-12-23")
        self.assertEqual(result["candidate_count"], 1)
        item = result["candidates"][0]
        self.assertEqual(item["first_seen"], "2026-12-01")
        self.assertEqual(item["last_seen"], "2026-12-23")
        self.assertEqual(item["review_status"], "approved_for_trial")
        self.assertEqual(item["execution_status"], "not_run")
        self.assertEqual(item["license_status"], "identified")

    def test_unknown_license_is_recorded_as_unknown_not_approved(self):
        discovery = {"projects": [{
            "name": "example/unknown",
            "license": "UNCONFIRMED",
            "categories": [],
            "capability_gaps": []
        }]}
        result = REGISTRY.merge_candidates(discovery, today="2026-12-23")
        item = result["candidates"][0]
        self.assertEqual(item["license_status"], "unknown")
        self.assertEqual(item["integration_status"], "not_integrated")
        self.assertEqual(item["execution_status"], "not_run")

    def test_registry_is_bounded(self):
        discovery = {"projects": [
            {"name": f"example/tool-{i}", "stars": i, "score": i}
            for i in range(510)
        ]}
        result = REGISTRY.merge_candidates(discovery, today="2026-12-23")
        self.assertEqual(result["candidate_count"], 500)


if __name__ == "__main__":
    unittest.main()
