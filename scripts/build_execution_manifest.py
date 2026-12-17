#!/usr/bin/env python3
"""Build an evidence-honest readiness manifest for coordinated workstreams."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def build_manifest(plan: dict[str, Any], departments: dict[str, Any],
                   capabilities: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(plan, dict) or not isinstance(plan.get("workstreams"), list):
        raise ValueError("plan must contain a workstreams list")
    dept_index = {item.get("id"): item for item in departments.get("departments", [])
                  if isinstance(item, dict) and isinstance(item.get("id"), str)}
    domain_index = {item.get("id"): set(item.get("capabilities", []))
                    for item in capabilities.get("domains", []) if isinstance(item, dict)}
    rows = []
    for index, stream in enumerate(plan["workstreams"]):
        if not isinstance(stream, dict):
            raise ValueError(f"workstream {index} must be an object")
        department_id = stream.get("department_id")
        domain = stream.get("domain")
        required = stream.get("required_capabilities", [])
        if not isinstance(required, list) or not all(isinstance(x, str) and x for x in required):
            raise ValueError(f"workstream {index} has invalid required_capabilities")
        department = dept_index.get(department_id)
        known_domain = domain in domain_index
        domain_capabilities = domain_index.get(domain, set())
        unknown = sorted(set(required) - domain_capabilities)
        reasons = []
        if department is None:
            reasons.append("department_not_registered")
        elif "all" not in department.get("domains", []) and domain not in department.get("domains", []):
            reasons.append("department_domain_mismatch")
        if not known_domain:
            reasons.append("domain_not_registered")
        if unknown:
            reasons.append("unknown_capabilities:" + ",".join(unknown))
        if not required:
            reasons.append("no_required_capabilities_declared")
        # The current registry has adapter-level support declarations but no
        # exact capability-to-adapter binding. Never infer executable coverage.
        reasons.append("exact_adapter_binding_not_yet_verified")
        rows.append({
            "workstream_index": index,
            "department_id": department_id,
            "domain": domain,
            "required_capabilities": required,
            "department_registered": department is not None,
            "department_status": department.get("status", "unknown") if department else "unregistered",
            "capabilities_valid": known_domain and not unknown and bool(required),
            "execution_status": "not_started",
            "readiness": "blocked" if len(reasons) > 1 else "adapter_mapping_required",
            "blockers": reasons,
        })
    ready_count = sum(row["readiness"] == "ready" for row in rows)
    blocked_count = sum(row["readiness"] == "blocked" for row in rows)
    mapping_count = sum(row["readiness"] == "adapter_mapping_required" for row in rows)
    return {
        "schema_version": 1,
        "task_id": str(plan.get("task_id", "")),
        "coordination_status": "readiness_assessed_execution_not_started",
        "execution_started": False,
        "workstream_count": len(rows),
        "ready_count": ready_count,
        "blocked_count": blocked_count,
        "adapter_mapping_required_count": mapping_count,
        "workstreams": rows,
        "policy": "A plan or readiness manifest is not execution evidence. Only an exact, verified adapter binding may mark a workstream ready.",
    }


def render_markdown(manifest: dict[str, Any]) -> str:
    lines = [
        "# Multi-department execution readiness",
        "",
        f"- Task ID: {manifest['task_id']}",
        f"- Workstreams: {manifest['workstream_count']}",
        f"- Ready: {manifest['ready_count']}",
        f"- Blocked: {manifest['blocked_count']}",
        f"- Adapter mapping required: {manifest['adapter_mapping_required_count']}",
        "- Execution started: no",
        "",
        "| Department | Domain | Readiness | Blockers |",
        "|---|---|---|---|",
    ]
    for row in manifest["workstreams"]:
        lines.append(
            f"| {row['department_id']} | {row['domain']} | {row['readiness']} | "
            f"{'; '.join(row['blockers']) or 'None'} |"
        )
    lines.extend(["", manifest["policy"], ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", required=True)
    parser.add_argument("--departments", required=True)
    parser.add_argument("--capabilities", required=True)
    parser.add_argument("--output-dir", default="department-plan")
    args = parser.parse_args()
    try:
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        departments = json.loads(Path(args.departments).read_text(encoding="utf-8"))
        capabilities = json.loads(Path(args.capabilities).read_text(encoding="utf-8"))
        manifest = build_manifest(plan, departments, capabilities)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "execution-readiness.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "EXECUTION-READINESS.md").write_text(render_markdown(manifest), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
