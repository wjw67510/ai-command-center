#!/usr/bin/env python3
"""Select bounded, policy-compliant context and editable files for the local AI agent."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

TEXT_SUFFIXES = {".md", ".py", ".json", ".yaml", ".yml", ".toml", ".sh", ".txt"}
MAX_CONTEXT_FILE_BYTES = 16 * 1024
MAX_EDITABLE_CONTEXT_BYTES = 12 * 1024
MAX_READONLY_CONTEXT_BYTES = 8 * 1024
PROTECTED_FILES = {
    "scripts/validate_agent_paths.py",
    "scripts/select_agent_context.py",
    "scripts/load_constraints.py",
    "scripts/write_task_receipt.py",
    "scripts/verify_task_receipt.py",
}
PROTECTED_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".jks"}
READONLY_PRIORITY = [
    "README.md",
    "AGENTS.md",
    "CONSTRAINTS.md",
    "config/projects.json",
    "config/departments.json",
    "docs/MULTI_DEPARTMENT_EXECUTION_READINESS.md",
    "docs/PROJECT_ONBOARDING.md",
]
DOMAIN_TERMS = {
    "content": {"content", "publishing", "article", "copy", "seo", "social", "platform", "headline", "writing"},
    "image": {"image", "visual", "design", "asset", "graphic", "illustration"},
    "video_audio": {"video", "audio", "media", "clip", "voice", "storyboard", "subtitle", "creative"},
    "business": {"business", "office", "document", "spreadsheet", "customer", "workflow"},
    "software": {"software", "engineering", "code", "script", "test", "build", "api"},
    "web_mobile": {"web", "mobile", "android", "apk", "app", "browser"},
    "security": {"security", "reverse", "audit", "apk", "binary", "threat", "rea"},
    "finance_crypto": {"solana", "meme", "token", "chain", "crypto", "defi", "wallet"},
    "data": {"data", "monitor", "metric", "analytics", "pipeline", "report"},
    "education": {"education", "course", "learning", "curriculum", "training"},
    "automation": {"automation", "mcp", "integration", "workflow", "agent"},
    "iot_robotics": {"iot", "robot", "device", "telemetry", "sensor"},
}
DOMAIN_PRIORITY_PATHS = {
    "content": ["docs/CONTENT_DEPARTMENT_EXECUTION.md"],
    "video_audio": ["docs/CONTENT_DEPARTMENT_EXECUTION.md"],
    "software": ["docs/MULTI_DEPARTMENT_EXECUTION_READINESS.md"],
    "automation": ["docs/MULTI_DEPARTMENT_EXECUTION_READINESS.md"],
    "security": ["docs/MULTI_DEPARTMENT_EXECUTION_READINESS.md"],
    "finance_crypto": ["docs/MULTI_DEPARTMENT_EXECUTION_READINESS.md"],
}


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", value.lower()))


def _protected_path(raw: str) -> bool:
    path = PurePosixPath(raw)
    if path.is_absolute() or not path.parts or ".." in path.parts:
        return True
    if raw.startswith((".github/", ".git/", "node_modules/", "vendor/", "data/")):
        return True
    if raw in PROTECTED_FILES or path.suffix.lower() in PROTECTED_SUFFIXES:
        return True
    if any(part.startswith(".env") or "secret" in part.lower() or "credential" in part.lower() for part in path.parts):
        return True
    return False


def _safe_size(root: Path, raw: str) -> int | None:
    if _protected_path(raw) or Path(raw).suffix.lower() not in TEXT_SUFFIXES:
        return None
    current = root
    for part in PurePosixPath(raw).parts:
        current = current / part
        try:
            if current.is_symlink():
                return None
            current.resolve(strict=False).relative_to(root)
        except (OSError, RuntimeError, ValueError):
            return None
    try:
        if not current.is_file():
            return None
        size = current.stat().st_size
    except OSError:
        return None
    return size if size <= MAX_CONTEXT_FILE_BYTES else None


def select_agent_context(
    registry: dict[str, Any],
    repository: str,
    tracked_paths: list[str],
    root: Path,
    domain: str,
    department_id: str,
    goal: str,
    task_id: str,
    max_files: int = 6,
    max_bytes: int = MAX_EDITABLE_CONTEXT_BYTES,
) -> tuple[list[str], list[str]]:
    """Return editable and read-only paths, bounded by the registered project policy."""
    if max_files < 1 or max_bytes < 1:
        raise ValueError("context limits must be positive")
    project = next(
        (item for item in registry.get("projects", []) if item.get("repository") == repository),
        None,
    )
    if project is None:
        raise ValueError(f"Repository is not registered: {repository}")
    prefixes = [
        str(item).strip("/") + "/"
        for item in project.get("agent_write_allowlist", [])
        if isinstance(item, str) and item.strip("/")
    ]
    if not prefixes:
        raise ValueError(f"No agent write allowlist is configured for {repository}")

    domain = (domain or "").strip().lower()
    hints = set(DOMAIN_TERMS.get(domain, set()))
    hints.update(_tokens(department_id))
    goal_tokens = _tokens(goal)
    priorities = DOMAIN_PRIORITY_PATHS.get(domain, [])
    root = root.resolve()
    ranked: list[tuple[int, str, int]] = []
    readonly_ranked: list[tuple[int, str, int]] = []

    for raw in sorted(set(tracked_paths)):
        size = _safe_size(root, raw)
        if size is None:
            continue
        path_tokens = _tokens(raw.replace("/", " ").replace("_", " ").replace("-", " "))
        score = 8 * len(path_tokens & hints) + 2 * len(path_tokens & goal_tokens)
        if raw in priorities:
            score += 100
        if raw in READONLY_PRIORITY:
            score += 40
        if any(raw.startswith(prefix) for prefix in prefixes):
            ranked.append((score, raw, size))
        else:
            readonly_ranked.append((score, raw, size))

    ranked.sort(key=lambda item: (-item[0], item[1]))
    editable: list[str] = []
    used_bytes = 0
    for _score, raw, size in ranked:
        if len(editable) >= max_files or used_bytes + size > max_bytes:
            continue
        editable.append(raw)
        used_bytes += size

    deliverable_domains = {"content", "image", "video_audio", "business", "data", "education"}
    if "deliverables/" in prefixes and domain in deliverable_domains:
        safe_task_id = re.sub(r"[^A-Za-z0-9_-]+", "-", task_id).strip("-")[:48] or "task"
        output_path = f"deliverables/agent-task-{safe_task_id}.md"
        if output_path not in tracked_paths and output_path not in editable:
            editable.insert(0, output_path)

    readonly_ranked.sort(key=lambda item: (-item[0], READONLY_PRIORITY.index(item[1]) if item[1] in READONLY_PRIORITY else len(READONLY_PRIORITY), item[1]))
    readonly: list[str] = []
    readonly_bytes = 0
    for _score, raw, size in readonly_ranked:
        if (
            raw not in editable
            and len(readonly) < 4
            and readonly_bytes + size <= MAX_READONLY_CONTEXT_BYTES
        ):
            readonly.append(raw)
            readonly_bytes += size

    return editable, readonly


def _write_nul_list(path: Path, values: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = b"".join(value.encode("utf-8") + b"\0" for value in values)
    path.write_bytes(payload)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--domain", default="auto-detect")
    parser.add_argument("--department", default="")
    parser.add_argument("--goal", default="")
    parser.add_argument("--task-id", default="task")
    parser.add_argument("--editable-output", required=True)
    parser.add_argument("--readonly-output", required=True)
    args = parser.parse_args()

    registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    raw_paths = subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0")
    tracked = [item.decode("utf-8", "surrogateescape") for item in raw_paths if item]
    editable, readonly = select_agent_context(
        registry,
        args.repository,
        tracked,
        Path.cwd(),
        args.domain,
        args.department,
        args.goal,
        args.task_id,
    )
    if not editable:
        raise SystemExit("No editable context file is available inside the registered allowlist.")
    _write_nul_list(Path(args.editable_output), editable)
    _write_nul_list(Path(args.readonly_output), readonly)
    print(f"Selected {len(editable)} editable file(s) and {len(readonly)} read-only context file(s).")
    for path in editable:
        print(f"EDIT {path}")
    for path in readonly:
        print(f"READ {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
