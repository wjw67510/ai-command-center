#!/usr/bin/env python3
"""Write a correlated execution receipt with an evidence-based delivery state."""
from __future__ import annotations
import json, os, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from load_constraints import constraints_block  # noqa: E402

task_id = os.environ.get("TASK_ID") or os.environ["GITHUB_RUN_ID"]
repository = os.environ["GITHUB_REPOSITORY"]
run_id = os.environ["GITHUB_RUN_ID"]
mode = os.environ.get("TASK_MODE", "unknown")
job_status = os.environ.get("JOB_STATUS", "unknown")
pr_file = pathlib.Path("ai-agent-result/PR_URL.txt")
pr_url = pr_file.read_text(encoding="utf-8").strip() if pr_file.is_file() else None
deliverable_files = []
root = pathlib.Path("deliverables")
if root.is_dir():
    for item in sorted(root.rglob("*")):
        if item.is_file() and not item.is_symlink() and item.stat().st_size > 0:
            deliverable_files.append(item.as_posix())
if job_status != "success":
    delivery_status = "failed"
elif mode != "ai-agent":
    delivery_status = "execution_only"
elif pr_url or deliverable_files:
    delivery_status = "delivered"
else:
    delivery_status = "needs_attention"
receipt = {
    "schema_version": 1, "task_id": task_id, "repository": repository,
    "parent_task_id": os.environ.get("PARENT_TASK_ID") or None,
    "department_id": os.environ.get("DEPARTMENT_ID") or None,
    "idempotency_key": os.environ.get("IDEMPOTENCY_KEY") or None,
    "workflow_run_id": run_id,
    "workflow_run_url": os.environ["GITHUB_SERVER_URL"] + "/" + repository + "/actions/runs/" + run_id,
    "commit_sha": os.environ["GITHUB_SHA"], "mode": mode,
    "task_goal": os.environ.get("TASK_GOAL", ""),
    "execution_status": job_status, "delivery_status": delivery_status,
    "pull_request_url": pr_url, "deliverable_files": deliverable_files,
    "constraints": constraints_block(mode=mode),
}
out = pathlib.Path("command-center-receipt/receipt.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
