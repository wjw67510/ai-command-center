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
                parent_task_id: str | None = None, dependencies: list[str] | None = None,
                max_attempts: int = 3) -> dict:
    if not task_id.strip() or not goal.strip() or not idempotency_key.strip():
        raise LedgerError("task_id, goal, and idempotency_key are required")
    if not isinstance(max_attempts, int) or max_attempts < 1 or max_attempts > 10:
        raise LedgerError("max_attempts must be an integer from 1 to 10")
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
        "state": "planned", "attempt_count": 0, "max_attempts": max_attempts, "attempts": [],
        "last_run_id": None, "receipt_ref": None, "evidence": [], "history": [
            {"state": "planned", "at": _now(), "reason": "created"}
        ],
    }
    data["tasks"][task_id] = task
    data["idempotency_keys"][idempotency_key] = task_id
    _save(path, data)
    return task


def transition_task(path: pathlib.Path, task_id: str, new_state: str,
                    evidence: list[str] | None = None, reason: str = "",
                    run_id: str | None = None, attempt_id: str | None = None,
                    receipt_ref: str | None = None) -> dict:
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
    attempts = task.setdefault("attempts", [])
    active = next((item for item in reversed(attempts) if item.get("state") == "running"), None)
    if new_state == "queued" and old_state in {"failed", "blocked"} and active:
        raise LedgerError("cannot retry while a previous attempt is still running")
    if new_state == "queued" and old_state in {"failed", "blocked"}:
        if task["attempt_count"] >= task.get("max_attempts", 3):
            raise LedgerError("maximum task attempts reached; manual intervention required")
    if new_state == "running":
        unresolved = [
            dependency for dependency in task["dependencies"]
            if data["tasks"][dependency]["state"] != "succeeded"
        ]
        if unresolved:
            raise LedgerError("dependencies are not complete: " + ", ".join(unresolved))
        if active:
            raise LedgerError("task already has an active attempt")
        next_number = task["attempt_count"] + 1
        resolved_attempt_id = attempt_id or f"{task_id}:attempt:{next_number}"
        if any(item.get("attempt_id") == resolved_attempt_id for item in attempts):
            raise LedgerError(f"attempt ID already exists: {resolved_attempt_id}")
        task["attempt_count"] = next_number
        attempts.append({
            "attempt_id": resolved_attempt_id, "number": next_number,
            "state": "running", "started_at": _now(),
            "run_id": str(run_id) if run_id is not None else None,
            "finished_at": None, "receipt_ref": None, "evidence": [],
        })
        task["last_run_id"] = str(run_id) if run_id is not None else None
    elif new_state in {"succeeded", "failed", "blocked", "cancelled"} and active:
        active["state"] = new_state
        active["finished_at"] = _now()
        if run_id is not None:
            active["run_id"] = str(run_id)
            task["last_run_id"] = str(run_id)
        if receipt_ref:
            active["receipt_ref"] = receipt_ref
            task["receipt_ref"] = receipt_ref
        active["evidence"] = list(evidence)
    elif new_state == "succeeded" and not attempts:
        raise LedgerError("succeeded requires a recorded running attempt")
    if receipt_ref and not receipt_ref.strip():
        raise LedgerError("receipt_ref must be a non-empty string")
    if run_id is not None and not str(run_id).strip():
        raise LedgerError("run_id must be a non-empty value")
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
    create.add_argument("--max-attempts", type=int, default=3)
    transition = sub.add_parser("transition")
    transition.add_argument("--task-id", required=True)
    transition.add_argument("--state", required=True)
    transition.add_argument("--evidence", action="append", default=[])
    transition.add_argument("--reason", default="")
    transition.add_argument("--run-id")
    transition.add_argument("--attempt-id")
    transition.add_argument("--receipt-ref")
    args = parser.parse_args()
    try:
        path = pathlib.Path(args.ledger)
        if args.command == "create":
            result = create_task(path, args.task_id, args.goal, args.idempotency_key,
                                 args.parent_task_id, args.dependency, args.max_attempts)
        else:
            result = transition_task(
                path, args.task_id, args.state, args.evidence, args.reason,
                args.run_id, args.attempt_id, args.receipt_ref,
            )
    except LedgerError as exc:
        parser.exit(2, f"task ledger error: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
