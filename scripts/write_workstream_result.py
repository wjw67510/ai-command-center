#!/usr/bin/env python3
"""Write one atomic, newline-terminated workstream outcome record."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any


def build_result(
    *,
    task_id: str,
    department_id: str,
    repository: str,
    verify_outcome: str,
    job_outcome: str,
    target_conclusion: str = "",
    target_run_url: str = "",
) -> dict[str, Any]:
    required = {
        "task_id": task_id,
        "department_id": department_id,
        "repository": repository,
    }
    if any(not isinstance(value, str) or not value.strip() for value in required.values()):
        raise ValueError("task_id, department_id, and repository must be non-empty strings")
    if repository.count("/") != 1:
        raise ValueError("repository must use owner/name form")
    verified = verify_outcome == "success" and job_outcome == "success"
    status = "verified" if verified else ("failed" if job_outcome == "failure" else "not_started")
    return {
        **required,
        "status": status,
        "target_conclusion": target_conclusion or None,
        "target_run_url": target_run_url or None,
    }


def write_result(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--department-id", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--verify-outcome", default="")
    parser.add_argument("--job-outcome", default="unknown")
    parser.add_argument("--target-conclusion", default="")
    parser.add_argument("--target-run-url", default="")
    args = parser.parse_args()
    row = build_result(
        task_id=args.task_id,
        department_id=args.department_id,
        repository=args.repository,
        verify_outcome=args.verify_outcome,
        job_outcome=args.job_outcome,
        target_conclusion=args.target_conclusion,
        target_run_url=args.target_run_url,
    )
    write_result(Path(args.output), row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
