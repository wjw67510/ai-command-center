#!/usr/bin/env python3
"""Deterministic, auditable routing for AI Command Center tasks."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PROJECT_DEFAULT = "ai-command-center"
KEYWORDS = {
    "solana-meme-ai-researcher": (
        "solana", "meme coin", "memecoin", "金狗", "新币", "代币", "token",
        "pump.fun", "dex", "链上", "加密货币", "crypto", "gmgn", "ave",
    ),
    "rea-lab": (
        "逆向", "反编译", "apk", "android app", "electron", "asar",
        "manifest", "ghidra", "rizin", "ida", "接口分析", "网页逆向",
        "js bundle", "native binary",
    ),
}


def choose_project(goal: str, requested: str, domain: str, registry: dict) -> tuple[dict, str]:
    projects = {p["id"]: p for p in registry.get("projects", [])}
    if requested and requested != "auto-detect":
        if requested not in projects:
            raise ValueError(f"Unknown project id: {requested}")
        project = projects[requested]
        reason = "explicit project selection"
    else:
        normalized = goal.casefold()
        selected = None
        if any(k.casefold() in normalized for k in KEYWORDS["solana-meme-ai-researcher"]):
            selected = "solana-meme-ai-researcher"
        elif domain == "security" or any(k.casefold() in normalized for k in KEYWORDS["rea-lab"]):
            selected = "rea-lab"
        project = projects.get(selected or PROJECT_DEFAULT)
        reason = f"automatic routing by domain/keywords ({domain})"
    if project.get("status") not in {"active", "registered"}:
        raise ValueError(f"Project is not executable (status={project.get('status')}): {project['id']}")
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
        print(json.dumps({
            "project_id": project["id"],
            "repository": project["repository"],\n            "repository_name": project["repository"].split("/", 1)[1],
            "reason": reason,
            "dispatch_required": project["repository"] != "wjw67510/ai-command-center",
        }, ensure_ascii=False))
        return 0
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
        print(f"Routing failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
