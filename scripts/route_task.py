#!/usr/bin/env python3
"""Registry-driven, deterministic, auditable routing for AI Command Center tasks."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_DEFAULT = "ai-command-center"
EXECUTABLE_STATES = {"active", "registered"}


def _priority(project: dict) -> int:
    value = project.get("routing_priority", 0)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"routing_priority must be an integer: {project.get('id')}")
    return value


def choose_project(goal: str, requested: str, domain: str, registry: dict) -> tuple[dict, str]:
    projects = {p["id"]: p for p in registry.get("projects", [])}
    if requested and requested != "auto-detect":
        if requested not in projects:
            raise ValueError(f"Unknown project id: {requested}")
        project = projects[requested]
        reason = "explicit project selection"
    else:
        normalized = goal.casefold()
        keyword_matches = []
        for project in projects.values():
            matched = [
                keyword for keyword in project.get("routing_keywords", [])
                if isinstance(keyword, str) and keyword and keyword.casefold() in normalized
            ]
            if matched:
                keyword_matches.append((
                    max(len(keyword) for keyword in matched),
                    len(matched),
                    _priority(project),
                    project["id"],
                    project,
                    matched,
                ))

        if keyword_matches:
            keyword_matches.sort(key=lambda item: (item[0], item[1], item[2], item[3]), reverse=True)
            best = keyword_matches[0]
            project = best[4]
            reason = "registry keyword match: " + ", ".join(sorted(best[5], key=len, reverse=True)[:3])
        elif domain and domain != "auto-detect":
            domain_matches = [
                p for p in projects.values()
                if domain in p.get("routing_domains", [])
            ]
            if domain_matches:
                domain_matches.sort(key=lambda p: (_priority(p), p["id"]), reverse=True)
                project = domain_matches[0]
                reason = f"registry domain match: {domain}"
            else:
                project = projects.get(PROJECT_DEFAULT)
                reason = f"no specialist registered for domain {domain}; using coordinator"
        else:
            project = projects.get(PROJECT_DEFAULT)
            reason = "default coordinator route"

    if project is None:
        raise ValueError(f"Default project is missing from registry: {PROJECT_DEFAULT}")
    if project.get("status") not in EXECUTABLE_STATES:
        raise ValueError(f"Project is not executable (status={project.get('status')}): {project['id']}")
    repository = project.get("repository", "")
    parts = repository.split("/")
    if len(parts) != 2 or not all(parts):
        raise ValueError(f"Invalid repository owner/name for project: {project['id']}")
    return project, reason


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", required=True)
    parser.add_argument("--goal", required=True)
    parser.add_argument("--project", default="auto-detect")
    parser.add_argument("--domain", default="auto-detect")
    args = parser.parse_args()
    try:
        registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
        project, reason = choose_project(args.goal, args.project, args.domain, registry)
        owner, repository_name = project["repository"].split("/", 1)
        print(json.dumps({
            "project_id": project["id"],
            "repository": project["repository"],
            "repository_owner": owner,
            "repository_name": repository_name,
            "reason": reason,
            "dispatch_required": project["repository"] != "wjw67510/ai-command-center",
        }, ensure_ascii=False))
        return 0
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
        print(f"Routing failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
