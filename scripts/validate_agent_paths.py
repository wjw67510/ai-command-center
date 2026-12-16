#!/usr/bin/env python3
"""Fail-closed validation of agent-modified paths against the project registry."""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys


def git_paths(root: pathlib.Path, staged: bool) -> set[str]:
    if staged:
        output = subprocess.check_output(
            ["git", "diff", "--cached", "--name-only", "-z"], cwd=root
        )
        return {item.decode("utf-8", "surrogateescape") for item in output.split(b"\0") if item}
    tracked = subprocess.check_output(
        ["git", "diff", "HEAD", "--name-only", "-z"], cwd=root
    )
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard", "-z"], cwd=root
    )
    return {
        item.decode("utf-8", "surrogateescape")
        for output in (tracked, untracked)
        for item in output.split(b"\0")
        if item
    }


def unsafe_filesystem_path(root: pathlib.Path, raw: str) -> str | None:
    path = pathlib.PurePosixPath(raw)
    if path.is_absolute() or not path.parts or ".." in path.parts or ".git" in path.parts:
        return "unsafe path syntax"
    current = root
    for part in path.parts:
        current = current / part
        try:
            if current.is_symlink():
                return "symlink component"
            resolved = current.resolve(strict=False)
            resolved.relative_to(root)
        except (OSError, RuntimeError, ValueError):
            return "path resolves outside workspace or cannot be inspected"
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("registry")
    parser.add_argument("repository")
    parser.add_argument("--staged", action="store_true", help="validate staged paths before commit")
    args = parser.parse_args()

    root = pathlib.Path.cwd().resolve()
    registry = json.loads(pathlib.Path(args.registry).read_text(encoding="utf-8"))
    project = next(
        (item for item in registry.get("projects", []) if item.get("repository") == args.repository),
        None,
    )
    if project is None:
        raise SystemExit("Repository is not registered.")
    prefixes = [
        str(item).strip("/") + "/"
        for item in project.get("agent_write_allowlist", [])
        if isinstance(item, str) and item.strip("/")
    ]
    if not prefixes:
        raise SystemExit("No valid agent write allowlist configured; refusing changes.")

    changed = sorted(git_paths(root, args.staged))
    rejected = []
    for raw in changed:
        if not any(raw.startswith(prefix) for prefix in prefixes):
            rejected.append(f"{raw} (outside registered allowlist)")
            continue
        reason = unsafe_filesystem_path(root, raw)
        if reason:
            rejected.append(f"{raw} ({reason})")

    if rejected:
        print("Agent path policy rejected the following changes:", file=sys.stderr)
        print("\n".join(rejected), file=sys.stderr)
        return 4
    print(f"Agent path policy passed for {len(changed)} changed path(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
