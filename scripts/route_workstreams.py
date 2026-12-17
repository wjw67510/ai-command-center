#!/usr/bin/env python3
"""Create deterministic per-workstream routes without claiming dispatch or execution."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

EXECUTABLE_STATES = {"active", "registered"}


def _task_id(parent_id: str, index: int, department: str, domain: str) -> str:
    raw = f"{parent_id}|{index}|{department}|{domain}".encode()
    return hashlib.sha256(raw).hexdigest()[:20]


def build_routes(plan: dict[str, Any], projects: dict[str, Any],
                 capabilities: dict[str, Any]) -> dict[str, Any]:
    streams = plan.get("workstreams")
    if not isinstance(streams, list) or not streams:
        raise ValueError("plan must contain at least one workstream")
    project_list = projects.get("projects", [])
    if not isinstance(project_list, list):
        raise ValueError("project registry must contain a projects list")
    domain_index = {
        item.get("id"): set(item.get("capabilities", []))
        for item in capabilities.get("domains", []) if isinstance(item, dict)
    }
    rows = []
    seen = set()
    for index, stream in enumerate(streams):
        if not isinstance(stream, dict):
            raise ValueError(f"workstream {index} must be an object")
        department = stream.get("department_id")
        domain = stream.get("domain")
        required = stream.get("required_capabilities", [])
        if not isinstance(department, str) or not department or not isinstance(domain, str) or not domain:
            raise ValueError(f"workstream {index} requires department_id and domain")
        if not isinstance(required, list) or not all(isinstance(x, str) and x for x in required):
            raise ValueError(f"workstream {index} has invalid required_capabilities")
        key = (department, domain)
        if key in seen:
            raise ValueError(f"duplicate workstream route: {key}")
        seen.add(key)

        blockers = []
        known_caps = domain_index.get(domain)
        if known_caps is None:
            blockers.append("domain_not_registered")
        else:
            unknown = sorted(set(required) - known_caps)
            if unknown:
                blockers.append("unknown_required_capabilities:" + ",".join(unknown))
        if not required:
            blockers.append("required_capabilities_not_declared")

        candidates = [
            p for p in project_list
            if isinstance(p, dict)
            and p.get("status") in EXECUTABLE_STATES
            and domain in p.get("domains", [])
            and isinstance(p.get("repository"), str)
            and len(p["repository"].split("/")) == 2
        ]
        if not candidates:
            selected = None
            blockers.append("no_registered_project_for_domain")
        else:
            candidates.sort(key=lambda p: (
                domain in p.get("routing_domains", []),
                p.get("routing_priority", 0) if isinstance(p.get("routing_priority", 0), int) else 0,
                p.get("id", ""),
            ), reverse=True)
            selected = candidates[0]

        rows.append({
            "workstream_index": index,
            "workstream_task_id": _task_id(
                str(plan.get("task_id", "")), index, department, domain
            ),
            "department_id": department,
            "domain": domain,
            "role": stream.get("role", "supporting"),
            "required_capabilities": required,
            "project_id": selected.get("id") if selected else None,
            "repository": selected.get("repository") if selected else None,
            "route_status": "blocked" if blockers else "routed_not_dispatched",
            "blockers": blockers,
            "dispatch_status": "not_attempted",
            "execution_status": "not_started",
            "evidence": None,
        })

    return {
        "schema_version": 1,
        "parent_task_id": str(plan.get("task_id", "")),
        "coordination_status": "routes_prepared_dispatch_not_started",
        "workstream_count": len(rows),
        "routed_count": sum(x["route_status"] == "routed_not_dispatched" for x in rows),
        "blocked_count": sum(x["route_status"] == "blocked" for x in rows),
        "execution_started": False,
        "workstreams": rows,
        "policy": (
            "Routing is not dispatch. Dispatch acceptance is not execution. "
            "Only a verified target workflow receipt may establish completion."
        ),
    }


def render_markdown(result: dict[str, Any]) -> str:
    lines = [
        "# Workstream routing",
        "",
        f"- Parent task: {result['parent_task_id']}",
        f"- Workstreams: {result['workstream_count']}",
        f"- Routed (not dispatched): {result['routed_count']}",
        f"- Blocked: {result['blocked_count']}",
        "- Dispatch started: no",
        "- Execution started: no",
        "",
        "| Department | Domain | Project | Repository | Status | Blockers |",
        "|---|---|---|---|---|---|",
    ]
    for row in result["workstreams"]:
        lines.append(
            f"| {row['department_id']} | {row['domain']} | {row['project_id'] or '—'} | "
            f"{row['repository'] or '—'} | {row['route_status']} | "
            f"{'; '.join(row['blockers']) or 'None'} |"
        )
    lines.extend(["", result["policy"], ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", required=True)
    parser.add_argument("--projects", required=True)
    parser.add_argument("--capabilities", required=True)
    parser.add_argument("--output-dir", default="department-plan")
    args = parser.parse_args()
    try:
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        projects = json.loads(Path(args.projects).read_text(encoding="utf-8"))
        capabilities = json.loads(Path(args.capabilities).read_text(encoding="utf-8"))
        result = build_routes(plan, projects, capabilities)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "workstream-routes.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "WORKSTREAM-ROUTES.md").write_text(render_markdown(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
