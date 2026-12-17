#!/usr/bin/env python3
"""Plan the next dependency-safe workstream wave from verified prior outcomes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from scripts.prepare_workstream_dispatch import build_dispatch_matrix


def plan_next_wave(routes: dict[str, Any], plan: dict[str, Any],
                   projects: dict[str, Any], outcomes: list[dict[str, Any]]) -> dict[str, Any]:
    outcome_by_department: dict[str, str] = {}
    for item in outcomes:
        department = item.get("department_id")
        status = item.get("status")
        if not isinstance(department, str) or not department:
            raise ValueError("each outcome needs a department_id")
        if status not in {"verified", "failed", "blocked", "not_started"}:
            raise ValueError(f"unsupported outcome status for {department}: {status}")
        if department in outcome_by_department:
            raise ValueError(f"duplicate outcome for department: {department}")
        outcome_by_department[department] = status

    ready_rows = []
    waiting = []
    blocked = []
    for row in routes.get("workstreams", []):
        if not isinstance(row, dict):
            raise ValueError("every workstream route must be an object")
        dependencies = row.get("depends_on_departments", [])
        if not dependencies:
            continue
        failed_dependencies = [
            dep for dep in dependencies
            if outcome_by_department.get(dep) in {"failed", "blocked"}
        ]
        if failed_dependencies:
            blocked.append({
                "department_id": row.get("department_id"),
                "reason": "dependency_failed",
                "dependencies": failed_dependencies,
            })
            continue
        unresolved = [
            dep for dep in dependencies
            if outcome_by_department.get(dep) != "verified"
        ]
        if unresolved:
            waiting.append({
                "department_id": row.get("department_id"),
                "waiting_on": unresolved,
            })
            continue
        ready = dict(row)
        ready["depends_on_departments"] = []
        ready_rows.append(ready)

    ready_routes = dict(routes)
    ready_routes["workstreams"] = ready_rows
    dispatch = build_dispatch_matrix(ready_routes, plan, projects)
    return {
        "schema_version": 1,
        "parent_task_id": dispatch["parent_task_id"],
        "wave": "next_dependency_wave",
        "dispatch_policy": "only dependencies with verified receipts may advance",
        "matrix": dispatch["matrix"],
        "matrix_json": dispatch["matrix_json"],
        "dispatch_ready_count": dispatch["dispatch_ready_count"],
        "waiting_on_dependencies": waiting,
        "blocked": blocked + dispatch["blocked"],
        "dispatch_started": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--routes", required=True)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--projects", required=True)
    parser.add_argument("--outcomes", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--github-output")
    args = parser.parse_args()
    try:
        result = plan_next_wave(
            json.loads(Path(args.routes).read_text(encoding="utf-8")),
            json.loads(Path(args.plan).read_text(encoding="utf-8")),
            json.loads(Path(args.projects).read_text(encoding="utf-8")),
            json.loads(Path(args.outcomes).read_text(encoding="utf-8")),
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    if args.github_output:
        with Path(args.github_output).open("a", encoding="utf-8") as handle:
            handle.write("matrix=" + result["matrix_json"] + "\\n")
            handle.write("dispatch_ready_count=" + str(result["dispatch_ready_count"]) + "\\n")
    print(json.dumps({k: v for k, v in result.items() if k != "matrix_json"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
