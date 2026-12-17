#!/usr/bin/env python3
"""Build a validated, explicitly non-executing multi-department task plan."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED_FIELDS = {"domain", "department_id", "role", "execution_status"}


def build_plan(task_id: str, task_goal: str, lead_domain: str, workstreams: Any) -> dict:
    if not isinstance(workstreams, list) or len(workstreams) < 2:
        raise ValueError("A coordinated plan must contain at least two workstreams.")
    seen = set()
    for index, item in enumerate(workstreams):
        if not isinstance(item, dict) or not REQUIRED_FIELDS.issubset(item):
            raise ValueError(f"Workstream {index} is missing required fields.")
        if item["execution_status"] != "planned_not_executed":
            raise ValueError("Planning stage cannot claim execution.")
        key = (item["domain"], item["department_id"])
        if key in seen:
            raise ValueError(f"Duplicate workstream: {key}")
        seen.add(key)
        caps = item.get("required_capabilities", [])
        if not isinstance(caps, list) or not all(isinstance(cap, str) for cap in caps):
            raise ValueError(f"Workstream {index} has invalid required_capabilities.")
    if not all(isinstance(value, str) and value.strip() for value in (task_id, task_goal, lead_domain)):
        raise ValueError("task_id, task_goal, and lead_domain must be non-empty strings.")
    if not any(item["domain"] == lead_domain and item["role"] == "lead" for item in workstreams):
        raise ValueError("The lead domain must have a lead workstream.")
    return {
        "schema_version": 1,
        "task_id": task_id,
        "task_goal": task_goal,
        "lead_domain": lead_domain,
        "coordination_status": "plan_created_execution_not_started",
        "workstreams": workstreams,
    }


def render_markdown(plan: dict) -> str:
    lines = [
        "# Multi-department task plan", "",
        f"- Task ID: {plan['task_id']}",
        f"- Goal: {plan['task_goal']}",
        f"- Lead domain: {plan['lead_domain']}",
        "- Status: plan created; no department execution has started.", "",
        "| Role | Department | Domain | Required capabilities | Status |",
        "|---|---|---|---|---|",
    ]
    for item in plan["workstreams"]:
        caps = ", ".join(item.get("required_capabilities", [])) or "Not registered"
        lines.append(
            f"| {item['role']} | {item['department_id']} | {item['domain']} | {caps} | {item['execution_status']} |"
        )
    lines.extend([
        "", "## Execution boundary", "",
        "This artifact records decomposition only. It is not evidence of agent execution,",
        "cross-department completion, publication, deployment, or external side effects.", "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--task-goal", required=True)
    parser.add_argument("--lead-domain", required=True)
    parser.add_argument("--workstreams-json", required=True)
    parser.add_argument("--output-dir", default="department-plan")
    args = parser.parse_args()
    try:
        workstreams = json.loads(args.workstreams_json)
        plan = build_plan(args.task_id, args.task_goal, args.lead_domain, workstreams)
    except (json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "PLAN.md").write_text(render_markdown(plan), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
