#!/usr/bin/env python3
"""Parse the GitHub Issue Form into structured command-intake fields."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


def section(body: str, heading: str) -> str:
    pattern = re.compile(
        rf"^###\s+{re.escape(heading)}\s*\r?\n(.*?)(?=^###\s+|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(body)
    if not match:
        return ""
    value = match.group(1).strip()
    if value.casefold() in {"_no response_", "no response"}:
        return ""
    return value


def infer_format(value: str) -> str:
    value = value.casefold()
    if any(word in value for word in ("image", "cover", "图片", "封面", "设计图")):
        return "image-production-brief"
    if any(word in value for word in ("video", "audio", "视频", "音频", "短片")):
        return "video-production-brief"
    if any(word in value for word in ("spreadsheet", "excel", "表格", "电子表格")):
        return "spreadsheet"
    if any(word in value for word in ("code", "代码", "程序", "源码")):
        return "code"
    if any(word in value for word in ("report", "报告", "分析报告")):
        return "report"
    if any(word in value for word in ("document", "文档", "文章", "稿件")):
        return "document"
    return "best-fit"


def parse_issue(body: str, registry: dict, capabilities: dict) -> dict:
    project_value = section(body, "Target project or repository")
    domain_value = section(body, "Work domain") or "auto-detect"
    desired = section(body, "Desired result")
    deliverable = section(body, "Expected deliverable")
    constraints = section(body, "Constraints")

    projects = registry.get("projects", [])
    project_id = "auto-detect"
    if project_value:
        match = next(
            (p for p in projects if p.get("id", "").casefold() == project_value.casefold()
             or p.get("repository", "").casefold() == project_value.casefold()),
            None,
        )
        project_id = match["id"] if match else project_value

    known_domains = {item["id"] for item in capabilities.get("domains", [])}
    if domain_value not in known_domains and domain_value != "auto-detect":
        domain_value = "auto-detect"

    goal = desired or body.strip()
    additions = []
    if deliverable:
        additions.append("Expected deliverable: " + deliverable)
    if constraints:
        additions.append("Constraints: " + constraints)
    if additions:
        goal = goal.rstrip() + "\n\n" + "\n".join(additions)

    return {
        "goal": goal,
        "project_id": project_id,
        "task_domain": domain_value,
        "deliverable_format": infer_format(deliverable),
    }


def write_outputs(values: dict, output_path: str) -> None:
    goal = values["goal"]
    delimiter = "TASK_" + hashlib.sha256(goal.encode("utf-8")).hexdigest()[:16]
    while delimiter in goal:
        delimiter += "_X"
    with Path(output_path).open("a", encoding="utf-8") as output:
        output.write(f"goal<<{delimiter}\n{goal}\n{delimiter}\n")
        output.write(f"project_id={values['project_id']}\n")
        output.write(f"domain={values['task_domain']}\n")
        output.write(f"format={values['deliverable_format']}\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", required=True)
    parser.add_argument("--capabilities", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    body = __import__("sys").stdin.read()
    registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    capabilities = json.loads(Path(args.capabilities).read_text(encoding="utf-8"))
    write_outputs(parse_issue(body, registry, capabilities), args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
