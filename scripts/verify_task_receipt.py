#!/usr/bin/env python3
"""Verify a downloaded cross-repository receipt and its referenced deliverable evidence."""
from __future__ import annotations
import argparse, json, pathlib, re, sys

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--artifact-dir", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    receipt = json.loads(pathlib.Path(args.receipt).read_text(encoding="utf-8"))
    required = {
        "schema_version": 1, "task_id": args.task_id, "repository": args.repository,
        "workflow_run_id": str(args.run_id), "mode": "ai-agent",
        "execution_status": "success", "delivery_status": "delivered",
    }
    errors = [f"{key}: expected {expected!r}, got {receipt.get(key)!r}"
              for key, expected in required.items() if receipt.get(key) != expected]
    if not receipt.get("task_goal") or not receipt.get("commit_sha") or not receipt.get("workflow_run_url"):
        errors.append("receipt is missing task goal, commit SHA, or workflow URL")
    artifact_root = pathlib.Path(args.artifact_dir).resolve()
    pr_url = receipt.get("pull_request_url")
    if pr_url:
        prefix = "https://github.com/" + args.repository + "/pull/"
        if not isinstance(pr_url, str) or not re.fullmatch(re.escape(prefix) + r"[1-9][0-9]*", pr_url):
            errors.append("pull request URL does not match the target repository")
        elif not (artifact_root / "ai-agent-result" / "changes.patch").is_file():
            errors.append("receipt claims a pull request but the patch artifact is missing")
    files = receipt.get("deliverable_files")
    if not isinstance(files, list):
        errors.append("deliverable_files must be a list")
        files = []
    for raw in files:
        if not isinstance(raw, str):
            errors.append("deliverable path is not a string")
            continue
        rel = pathlib.PurePosixPath(raw)
        if rel.is_absolute() or ".." in rel.parts:
            errors.append(f"unsafe deliverable path: {raw}")
            continue
        candidate = artifact_root.joinpath(*rel.parts)
        try:
            candidate.resolve(strict=True).relative_to(artifact_root)
        except (OSError, RuntimeError, ValueError):
            errors.append(f"deliverable missing or escapes artifact directory: {raw}")
            continue
        if candidate.is_symlink() or not candidate.is_file() or candidate.stat().st_size == 0:
            errors.append(f"deliverable is not a non-empty regular file: {raw}")
    if not pr_url and not files:
        errors.append("no pull request or non-empty deliverable was evidenced")
    if errors:
        print("Cross-repository receipt verification failed:", file=sys.stderr)
        print("\n".join(errors), file=sys.stderr)
        return 5
    print("Verified task receipt, target run identity, successful execution, and delivered evidence.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
