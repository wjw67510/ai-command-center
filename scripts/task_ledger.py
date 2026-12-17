#!/usr/bin/env python3
"""Small, deterministic task-state ledger for command-center workflow artifacts.

The ledger is a workflow artifact, not a hosted database. It records validated
state transitions and evidence references without claiming background execution.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import tempfile
from datetime import datetime, timezone

STATES = {"planned", "queued", "running", "succeeded", "failed", "blocked", "cancelled"}
TRANSITIONS = {
    "planned": {"queued", "blocked", "cancelled"},
    "queued": {"running", "blocked", "cancelled"},
    "running": {"succeeded", "failed", "blocked", "cancelled"},
    "blocked": {"queued", "cancelled"},
    "failed": {"queued", "cancelled"},
    "succeeded": set(),
    "cancelled": set(),
}


class LedgerError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load(path: pathlib.Path) -> dict:
    if not path.exists():
        return {"schema_version": 1, "tasks": {}, "idempotency_keys": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LedgerError(f"cannot read ledger: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise LedgerError("unsupported or malformed ledger")
    if not isinstance(data.get("tasks"), dict) or not isinstance(data.get("idempotency_keys"), dict):
        raise LedgerError("ledger tasks and idempotency_keys must be objects")
    return data


def _save(path: pathlib.Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def create_task(path: pathlib.Path, task_id: str, goal: str, idempotency_key: str,
                parent_task_id: str | None = None, dependencies: list[str] | None = None) -> dict:
    if not task_id.strip() or not goal.strip() or not idempotency_key.strip():
        raise LedgerError("task_id, goal, and idempotency_key are required")
    data = _load(path)
    if task_id in data["tasks"]:
        raise LedgerError(f"task already exists: {task_id}")
    existing = data["idempotency_keys"].get(idempotency_key)
    if existing:
        raise LedgerError(f"idempotency key already belongs to task: {existing}")
    dependencies = dependencies or []
    if len(dependencies) != len(set(dependencies)) or task_id in dependencies:
        raise LedgerError("dependencies must be unique and cannot include the task itself")
    missing = [item for item in dependencies if item not in data["tasks"]]
    if missing:
        raise LedgerError("unknown dependencies: " + ", ".join(missing))
    if parent_task_id and parent_task_id not in data["tasks"]:
        raise LedgerError(f"unknown parent task: {parent_task_id}")
    task = {
        "task_id": task_id, "goal": goal, "parent_task_id": parent_task_id,
        "dependencies": dependencies, "idempotency_key": idempotency_key,
        "state": "planned", "attempt_count": 0, "evidence": [], "history": [
            {"state": "planned", "at": _now(), "reason": "created"}
        ],
    }
    data["tasks"][task_id] = task
    data["idempotency_keys"][idempotency_key] = task_id
    _save(path, data)
    return task


def transition_task(path: pathlib.Path, task_id: str, new_state: str,
                    evidence: list[str] | None = None, reason: str = "") -> dict:
    if new_state not in STATES:
        raise LedgerError(f"unknown state: {new_state}")
    data = _load(path)
    task = data["tasks"].get(task_id)
    if task is None:
        raise LedgerError(f"unknown task: {task_id}")
    old_state = task["state"]
    if new_state not in TRANSITIONS.get(old_state, set()):
        raise LedgerError(f"invalid transition: {old_state} -> {new_state}")
    evidence = evidence or []
    if new_state == "succeeded" and not evidence:
        raise LedgerError("succeeded requires at least one evidence reference")
    if any(not isinstance(item, str) or not item.strip() for item in evidence):
        raise LedgerError("evidence references must be non-empty strings")
    if new_state == "queued" and old_state in {"failed", "blocked"}:
        # Re-queueing is allowed only under the original idempotency key.
        if data["idempotency_keys"].get(task["idempotency_key"]) != task_id:
            raise LedgerError("retry idempotency key does not match task")
    if new_state == "running":
        unresolved = [
            dependency for dependency in task["dependencies"]
            if data["tasks"][dependency]["state"] != "succeeded"
        ]
        if unresolved:
            raise LedgerError("dependencies are not complete: " + ", ".join(unresolved))
        task["attempt_count"] += 1
    task["state"] = new_state
    if evidence:
        task["evidence"].extend(item for item in evidence if item not in task["evidence"])
    task["history"].append({
        "state": new_state, "at": _now(), "reason": reason,
        "evidence": evidence,
    })
    _save(path, data)
    return task


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create")
    create.add_argument("--task-id", required=True)
    create.add_argument("--goal", required=True)
    create.add_argument("--idempotency-key", required=True)
    create.add_argument("--parent-task-id")
    create.add_argument("--dependency", action="append", default=[])
    transition = sub.add_parser("transition")
    transition.add_argument("--task-id", required=True)
    transition.add_argument("--state", required=True)
    transition.add_argument("--evidence", action="append", default=[])
    transition.add_argument("--reason", default="")
    args = parser.parse_args()
    try:
        path = pathlib.Path(args.ledger)
        if args.command == "create":
            result = create_task(path, args.task_id, args.goal, args.idempotency_key,
                                 args.parent_task_id, args.dependency)
        else:
            result = transition_task(path, args.task_id, args.state, args.evidence, args.reason)
    except LedgerError as exc:
        parser.exit(2, f"task ledger error: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
