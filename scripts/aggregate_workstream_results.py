#!/usr/bin/env python3
"""Aggregate per-workstream execution receipts into a truthful parent report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

STATUSES = {"verified", "failed", "blocked", "not_started"}


def aggregate(input_dir: Path) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    if input_dir.exists():
        for path in sorted(input_dir.glob("*.json")):
            try:
                item = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise ValueError(f"invalid workstream result {path.name}: {exc}") from exc
            if not isinstance(item, dict):
                raise ValueError(f"workstream result must be an object: {path.name}")
            required = ("task_id", "department_id", "repository", "status")
            if any(not isinstance(item.get(key), str) or not item[key].strip() for key in required):
                raise ValueError(f"workstream result missing required identity/status fields: {path.name}")
            if item["status"] not in STATUSES:
                raise ValueError(f"unsupported workstream status in {path.name}: {item['status']}")
            rows.append(item)
    ids = [item["task_id"] for item in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate child task IDs in aggregate input")
    counts = {status: sum(item["status"] == status for item in rows) for status in sorted(STATUSES)}
    overall = "verified" if rows and counts["verified"] == len(rows) else (
        "failed" if counts["failed"] else ("blocked" if counts["blocked"] else "incomplete")
    )
    return {
        "schema_version": 1,
        "overall_status": overall,
        "total": len(rows),
        "counts": counts,
        "workstreams": rows,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Workstream execution aggregate",
        "",
        f"- Overall status: **{report['overall_status']}**",
        f"- Eligible workstreams: **{report['total']}**",
        "",
        "| Department | Repository | Child task | Status | Target run |",
        "|---|---|---|---|---|",
    ]
    for item in report["workstreams"]:
        run = item.get("target_run_url") or "not located"
        lines.append(
            f"| {item['department_id']} | {item['repository']} | "
            f"{item['task_id']} | {item['status']} | {run} |"
        )
    if not report["workstreams"]:
        lines.append("| — | — | — | not_started | No per-workstream results were uploaded |")
    lines.extend(["", "## Counts", ""])
    for status, count in report["counts"].items():
        lines.append(f"- {status}: {count}")
    lines.extend([
        "",
        "A workstream is marked verified only when its target run completed successfully "
        "and the central receipt/evidence verifier passed. Dispatch acceptance alone is not success.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    try:
        report = aggregate(Path(args.input_dir))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "workstream-aggregate.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "WORKSTREAM-AGGREGATE.md").write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({"overall_status": report["overall_status"], "total": report["total"], "counts": report["counts"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
