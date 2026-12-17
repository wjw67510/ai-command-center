#!/usr/bin/env python3
"""Verify a correlated cross-repository receipt and its delivered evidence."""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from load_constraints import verify_constraints_block


def safe_regular_file(root: pathlib.Path, raw: str) -> pathlib.Path | None:
    rel = pathlib.PurePosixPath(raw)
    if rel.is_absolute() or not rel.parts or ".." in rel.parts or ".git" in rel.parts:
        return None
    current = root
    for part in rel.parts:
        current = current / part
        try:
            if current.is_symlink():
                return None
            current.resolve(strict=False).relative_to(root)
        except (OSError, RuntimeError, ValueError):
            return None
    try:
        resolved = current.resolve(strict=True)
        resolved.relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return None
    if not resolved.is_file() or resolved.stat().st_size <= 0:
        return None
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--artifact-dir", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--parent-task-id")
    parser.add_argument("--department-id")
    parser.add_argument("--idempotency-key")
    parser.add_argument("--pr-metadata", help="Live GitHub metadata for a claimed PR")
    parser.add_argument("--require-constraints", action="store_true", help="Require a valid constitution compliance block.")
    args = parser.parse_args()

    errors: list[str] = []
    try:
        receipt = json.loads(pathlib.Path(args.receipt).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read task receipt: {exc}", file=sys.stderr)
        return 5
    if not isinstance(receipt, dict):
        print("Task receipt must be a JSON object.", file=sys.stderr)
        return 5

    expected = {
        "schema_version": 1,
        "task_id": args.task_id,
        "repository": args.repository,
        "workflow_run_id": str(args.run_id),
        "mode": "ai-agent",
        "execution_status": "success",
        "delivery_status": "delivered",
    }
    for key, value in expected.items():
        if receipt.get(key) != value:
            errors.append(f"{key}: expected {value!r}, got {receipt.get(key)!r}")
    optional_identity = {
        "parent_task_id": args.parent_task_id,
        "department_id": args.department_id,
        "idempotency_key": args.idempotency_key,
    }
    for key, value in optional_identity.items():
        if value is not None and receipt.get(key) != value:
            errors.append(f"{key}: expected {value!r}, got {receipt.get(key)!r}")

    expected_url = f"https://github.com/{args.repository}/actions/runs/{args.run_id}"
    if receipt.get("workflow_run_url") != expected_url:
        errors.append("workflow_run_url does not match the target repository and run ID")
    commit_sha = receipt.get("commit_sha")
    if not isinstance(commit_sha, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", commit_sha):
        errors.append("commit_sha must be a full 40-character Git commit SHA")
    if not isinstance(receipt.get("task_goal"), str) or not receipt["task_goal"].strip():
        errors.append("receipt is missing task goal")

    if "constraints" in receipt:
        errors.extend(verify_constraints_block(receipt.get("constraints")))
    elif args.require_constraints:
        errors.append("constraints compliance block is required but missing")

    artifact_root = pathlib.Path(args.artifact_dir).resolve()
    pr_url = receipt.get("pull_request_url")
    if pr_url:
        prefix = f"https://github.com/{args.repository}/pull/"
        if not isinstance(pr_url, str) or not re.fullmatch(re.escape(prefix) + r"[1-9][0-9]*", pr_url):
            errors.append("pull request URL does not match the target repository")
        else:
            patch = safe_regular_file(artifact_root, "ai-agent-result/changes.patch")
            if patch is None:
                errors.append("receipt claims a pull request but a non-empty, safe changes.patch artifact is missing")
            if not args.pr_metadata:
                errors.append("receipt claims a pull request but live GitHub PR metadata was not supplied")
            else:
                try:
                    metadata = json.loads(pathlib.Path(args.pr_metadata).read_text(encoding="utf-8"))
                    metadata_url = metadata.get("url") or metadata.get("html_url")
                    metadata_state = metadata.get("state")
                    if metadata.get("merged") is True:
                        metadata_state = "MERGED"
                    head_ref = metadata.get("headRefName") or metadata.get("head", {}).get("ref", "")
                    is_draft = metadata.get("isDraft", metadata.get("draft", False))
                    if metadata_url != pr_url:
                        errors.append("live GitHub PR URL does not match the receipt")
                    if metadata_state not in {"OPEN", "open", "MERGED"}:
                        errors.append(f"live GitHub PR is not open or merged: {metadata_state!r}")
                    if is_draft is True:
                        errors.append("live GitHub PR is still a draft")
                    if not str(head_ref).startswith("ai-agent/"):
                        errors.append("live GitHub PR head branch is not an AI-agent task branch")
                except (OSError, json.JSONDecodeError, AttributeError) as exc:
                    errors.append(f"live GitHub PR metadata could not be read: {type(exc).__name__}")

    files = receipt.get("deliverable_files")
    if not isinstance(files, list):
        errors.append("deliverable_files must be a list")
        files = []
    for raw in files:
        if not isinstance(raw, str) or not raw.startswith("deliverables/"):
            errors.append(f"deliverable path is outside deliverables/: {raw!r}")
            continue
        if safe_regular_file(artifact_root, raw) is None:
            errors.append(f"deliverable is missing, empty, symlinked, or unsafe: {raw}")

    if not pr_url and not files:
        errors.append("no pull request or non-empty deliverable was evidenced")
    if errors:
        print("Cross-repository receipt verification failed:", file=sys.stderr)
        print("\n".join(errors), file=sys.stderr)
        return 5
    print("Verified task identity, target run URL, commit SHA, successful execution, and non-empty delivered evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
