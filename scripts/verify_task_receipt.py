#!/usr/bin/env python3
"""Verify task identity and concrete delivery evidence, including real PR metadata."""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--artifact-dir", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--pr-metadata", help="JSON returned by GitHub for the claimed PR")
    args = parser.parse_args()

    receipt = json.loads(pathlib.Path(args.receipt).read_text(encoding="utf-8"))
    required = {
        "schema_version": 1,
        "task_id": args.task_id,
        "repository": args.repository,
        "workflow_run_id": str(args.run_id),
        "mode": "ai-agent",
        "execution_status": "success",
        "delivery_status": "delivered",
    }
    errors = [
        f"{key}: expected {expected!r}, got {receipt.get(key)!r}"
        for key, expected in required.items()
        if receipt.get(key) != expected
    ]
    if not receipt.get("task_goal") or not receipt.get("commit_sha") or not receipt.get("workflow_run_url"):
        errors.append("receipt is missing task goal, commit SHA, or workflow URL")

    artifact_root = pathlib.Path(args.artifact_dir).resolve()
    pr_url = receipt.get("pull_request_url")
    if pr_url:
        prefix = "https://github.com/" + args.repository + "/pull/"
        if not isinstance(pr_url, str) or not re.fullmatch(re.escape(prefix) + r"[1-9][0-9]*", pr_url):
            errors.append("pull request URL does not match the target repository")
        else:
            patch = artifact_root / "ai-agent-result" / "changes.patch"
            if not patch.is_file() or patch.is_symlink() or patch.stat().st_size == 0:
                errors.append("receipt claims a pull request but a non-empty patch artifact is missing")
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
        if not isinstance(raw, str):
            errors.append("deliverable path is not a string")
            continue
        rel = pathlib.PurePosixPath(raw)
        if rel.is_absolute() or ".." in rel.parts or not rel.parts:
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
        print("Task receipt verification failed:", file=sys.stderr)
        print("\n".join(errors), file=sys.stderr)
        return 5
    print("Verified task identity, successful execution, and concrete delivered evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
