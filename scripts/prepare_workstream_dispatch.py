#!/usr/bin/env python3
"""Prepare the dependency-safe first dispatch wave for coordinated workstreams.

This module only builds a matrix. It never sends events or claims execution.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def build_dispatch_matrix(routes: dict[str, Any], plan: dict[str, Any],
                         projects: dict[str, Any]) -> dict[str, Any]:
    rows = routes.get("workstreams")
    if not isinstance(rows, list):
        raise ValueError("routes must contain a workstreams list")
    registry = {
        item.get("id"): item for item in projects.get("projects", [])
        if isinstance(item, dict)
    }
    goal = plan.get("task_goal")
    parent_id = routes.get("parent_task_id") or plan.get("task_id")
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("plan task_goal must be a non-empty string")
    if not isinstance(parent_id, str) or not parent_id:
        raise ValueError("parent task ID is required")

    matrix = []
    waiting = []
    blocked = []
    seen_ids = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("every workstream route must be an object")
        department = row.get("department_id")
        task_id = row.get("workstream_task_id")
        key = row.get("idempotency_key")
        if not all(isinstance(x, str) and x for x in (department, task_id, key)):
            raise ValueError("workstream department, task ID, and idempotency key are required")
        if task_id in seen_ids:
            raise ValueError(f"duplicate workstream task ID: {task_id}")
        seen_ids.add(task_id)
        if row.get("route_status") != "routed_not_dispatched":
            blocked.append({"department_id": department, "reason": row.get("blockers") or ["route_not_ready"]})
            continue
        dependencies = row.get("depends_on_departments", [])
        if dependencies:
            waiting.append({"department_id": department, "depends_on": dependencies})
            continue
        project = registry.get(row.get("project_id"))
        if not project or project.get("status") not in {"active", "registered"}:
            blocked.append({"department_id": department, "reason": ["project_not_executable_in_registry"]})
            continue
        repository = project.get("repository")
        if row.get("repository") != repository:
            blocked.append({"department_id": department, "reason": ["route_registry_repository_mismatch"]})
            continue
        if not isinstance(repository, str) or repository.count("/") != 1:
            blocked.append({"department_id": department, "reason": ["invalid_registered_repository"]})
            continue
        owner, name = repository.split("/", 1)
        if not owner or not name:
            blocked.append({"department_id": department, "reason": ["invalid_registered_repository"]})
            continue
        domain = row.get("domain")
        capabilities = row.get("required_capabilities", [])
        if not isinstance(domain, str) or not domain or not isinstance(capabilities, list):
            raise ValueError(f"invalid dispatch metadata for {department}")
        # Do not forward the unscoped parent request to child agents: it may
        # contain unrelated approval-gated actions. Each child receives a
        # bounded, repository-internal task. External side effects remain held
        # by the parent approval gate and the child repository's own controls.
        scoped_goal = (
            "Perform internal engineering, testing, research, and documentation "
            "improvements only within the assigned repository. Deliver a reviewed "
            "pull request or a concise evidence-backed report. If any requested "
            "work cannot be completed within this internal scope, record the "
            "blocker and continue with safe work.\\n\\n"
            f"Assigned department: {department}\\n"
            f"Work domain: {domain}\\nRequired capabilities: "
            f"{', '.join(capabilities) or 'not specified'}\\n"
            f"Parent task ID: {parent_id}\\nWorkstream task ID: {task_id}"
        )
        matrix.append({
            "department_id": department,
            "domain": domain,
            "repository": repository,
            "repository_owner": owner,
            "repository_name": name,
            "task_id": task_id,
            "parent_task_id": parent_id,
            "idempotency_key": key,
            "task_goal": scoped_goal,
        })

    matrix.sort(key=lambda item: (item["repository"], item["department_id"]))
    return {
        "schema_version": 1,
        "parent_task_id": parent_id,
        "dispatch_policy": "first_wave_only; dependent workstreams wait for verified dependency receipts",
        "matrix": matrix,
        "matrix_json": json.dumps({"include": matrix}, ensure_ascii=False, separators=(",", ":")),
        "dispatch_ready_count": len(matrix),
        "waiting_on_dependencies": waiting,
        "blocked": blocked,
        "dispatch_started": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--routes", required=True)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--projects", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--github-output")
    args = parser.parse_args()
    try:
        result = build_dispatch_matrix(
            json.loads(Path(args.routes).read_text(encoding="utf-8")),
            json.loads(Path(args.plan).read_text(encoding="utf-8")),
            json.loads(Path(args.projects).read_text(encoding="utf-8")),
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.github_output:
        with Path(args.github_output).open("a", encoding="utf-8") as handle:
            handle.write("matrix=" + result["matrix_json"] + "\n")
            handle.write("dispatch_ready_count=" + str(result["dispatch_ready_count"]) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "matrix_json"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
