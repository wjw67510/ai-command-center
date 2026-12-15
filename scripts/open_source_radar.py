#!/usr/bin/env python3
"""Discover active open-source GitHub projects; never clone, execute, or integrate them."""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config/open_source_radar.json").read_text(encoding="utf-8"))
OUT = pathlib.Path(os.environ.get("RADAR_OUTPUT_DIR", "open-source-radar-report"))
LICENSES = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0",
    "GPL-2.0", "GPL-3.0", "LGPL-2.1", "LGPL-3.0", "AGPL-3.0",
    "Unlicense", "CC0-1.0", "EPL-2.0", "0BSD"
}
SEARCHES = [
    ("AI agents", "AI agent framework"),
    ("MCP and tool integration", "MCP server"),
    ("Automation and browser workflows", "workflow automation browser"),
    ("Web and API monitoring", "API monitoring uptime"),
    ("Android and reverse engineering", "Android APK reverse engineering"),
    ("Data and blockchain analytics", "open source blockchain analytics"),
    ("Free self-hosting and deployment", "self hosted deployment platform"),
    ("Image video audio and content", "open source media generation editing"),
    ("Business productivity and education", "open source productivity knowledge management"),
    ("IoT and robotics", "open source robotics IoT")
]


def request_json(url: str, token: str) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "ai-command-center-open-source-radar"
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def score(repo: dict, today: dt.date) -> tuple[float, list[str]]:
    reasons = []
    stars = int(repo.get("stargazers_count") or 0)
    score_value = min(25.0, math.log10(stars + 1) * 8)
    pushed = (repo.get("pushed_at") or "")[:10]
    try:
        age = (today - dt.date.fromisoformat(pushed)).days
    except ValueError:
        age = 9999
    if age <= 30:
        score_value += 25
        reasons.append("近30天有更新")
    elif age <= 60:
        score_value += 18
        reasons.append("近60天有更新")
    elif age <= 105:
        score_value += 10
        reasons.append("近105天有更新")
    license_id = ((repo.get("license") or {}).get("spdx_id") or "NOASSERTION")
    if license_id in LICENSES:
        score_value += 15
        reasons.append(f"识别到开源许可证 {license_id}")
    elif license_id == "NOASSERTION":
        reasons.append("许可证未确认，不能直接集成")
    topics = repo.get("topics") or []
    if topics:
        score_value += min(10, len(topics) * 2)
        reasons.append("有项目主题标签")
    if repo.get("description"):
        score_value += 5
        reasons.append("有项目简介")
    if repo.get("has_wiki") or repo.get("has_discussions"):
        score_value += 3
    if repo.get("archived") or repo.get("disabled") or repo.get("fork"):
        score_value -= 100
    if stars < int(CONFIG["default_policy"]["minimum_stars"]):
        score_value -= 100
    if age > int(CONFIG["default_policy"]["recent_push_days"]):
        score_value -= 100
    return round(score_value, 1), reasons


def discover(token: str) -> list[dict]:
    today = dt.datetime.now(dt.timezone.utc).date()
    seen = {}
    min_date = today - dt.timedelta(days=int(CONFIG["default_policy"]["recent_push_days"]))
    for index, (category, terms) in enumerate(SEARCHES):
        query = f"{terms} stars:>={CONFIG['default_policy']['minimum_stars']} pushed:>={min_date.isoformat()}"
        params = urllib.parse.urlencode({"q": query, "sort": "updated", "order": "desc", "per_page": 30})
        url = "https://api.github.com/search/repositories?" + params
        try:
            payload = request_json(url, token)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"WARNING: category {category} could not be searched: {exc}", file=sys.stderr)
            time.sleep(7)
            continue
        for repo in payload.get("items", []):
            full_name = repo.get("full_name")
            if not full_name:
                continue
            value, reasons = score(repo, today)
            if value < 25:
                continue
            item = seen.setdefault(full_name, {
                "name": full_name,
                "url": repo.get("html_url"),
                "description": repo.get("description") or "",
                "language": repo.get("language"),
                "stars": repo.get("stargazers_count", 0),
                "forks": repo.get("forks_count", 0),
                "license": (repo.get("license") or {}).get("spdx_id") or "UNCONFIRMED",
                "pushed_at": repo.get("pushed_at"),
                "categories": [],
                "score": value,
                "evidence": reasons,
                "review_status": "candidate",
                "integration_status": "not_integrated"
            })
            if category not in item["categories"]:
                item["categories"].append(category)
            item["score"] = max(item["score"], value)
        # GitHub Search API has a relatively low rate limit; space requests out.
        if index < len(SEARCHES) - 1:
            time.sleep(7)
    return sorted(seen.values(), key=lambda x: (x["score"], x["stars"]), reverse=True)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    token = os.environ.get("GITHUB_TOKEN", "")
    projects = discover(token)
    generated = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    payload = {
        "generated_at": generated,
        "source": "GitHub public repository search API",
        "metadata_only": True,
        "projects_found": len(projects),
        "policy": "Discovery is not approval. No repository was cloned, executed, installed, or integrated.",
        "projects": projects
    }
    (OUT / "candidates.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Daily Open-Source Radar",
        "",
        f"- Generated: {generated}",
        "- Coverage: AI agents, MCP, automation, monitoring, Android/reverse engineering, data/blockchain, self-hosting, media, productivity, education, IoT/robotics.",
        f"- Candidates: {len(projects)}",
        "- Source: GitHub public repository search API.",
        "- Safety: metadata-only discovery; no cloning, execution, dependency installation, auto-merge, or automatic integration.",
        "- Important: ranking is a triage heuristic, not a security audit or endorsement. License, security, maintenance, compatibility, and capability-gap fit require review.",
        "",
        "## Highest-priority candidates",
        ""
    ]
    for item in projects[:50]:
        categories = ", ".join(item["categories"])
        desc = item["description"].replace("\n", " ").strip()
        lines.extend([
            f"### [{item['name']}]({item['url']})",
            f"- Score: {item['score']} | Stars: {item['stars']} | Language: {item['language'] or 'unknown'} | License: {item['license']}",
            f"- Updated: {item['pushed_at'] or 'unknown'} | Areas: {categories}",
            f"- Why surfaced: {'; '.join(item['evidence'])}",
            f"- Description: {desc[:350]}",
            "- Decision: candidate only; not integrated.",
            ""
        ])
    if not projects:
        lines.extend(["No candidates passed the metadata filters in this run.", ""])
    lines.extend([
        "## Integration gate",
        "A candidate may be integrated only after checking capability fit, license compatibility, repository health, security advisories and dependency chain, documentation/tests, runtime cost, integration effort, and duplication with existing adapters.",
        "A review-approved candidate is integrated through a separate change with tests and a rollback path. Never execute unknown repository code in the discovery job."
    ])
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Open-source radar completed: {len(projects)} candidates; metadata-only; no code was executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
