# Task state ledger

The command center now has a deterministic, append-history task ledger helper.
It is intended to travel with a workflow run as a JSON artifact; it is **not**
a hosted database, cross-run scheduler, or always-on worker.

## Contract

- States: `planned`, `queued`, `running`, `succeeded`, `failed`, `blocked`, `cancelled`.
- Every task has a unique task ID and idempotency key, optional parent, dependencies,
  attempt count, evidence references, and an ordered state history.
- State changes are checked against an explicit transition table. Terminal
  `succeeded` and `cancelled` tasks cannot be reopened.
- A task cannot enter `running` until every dependency is `succeeded`.
- `succeeded` requires at least one evidence reference; a successful process
  without evidence is not accepted as a completed task.
- Failed or blocked work may be re-queued under its original idempotency identity.
- Writes use a temporary file and atomic replacement to avoid partially-written
  JSON after an interrupted process.

## Example

```bash
python scripts/task_ledger.py --ledger command-center-ledger/ledger.json create \
  --task-id TASK-0001 --goal "Prepare a verified report" --idempotency-key request-001
python scripts/task_ledger.py --ledger command-center-ledger/ledger.json transition \
  --task-id TASK-0001 --state queued
python scripts/task_ledger.py --ledger command-center-ledger/ledger.json transition \
  --task-id TASK-0001 --state running
python scripts/task_ledger.py --ledger command-center-ledger/ledger.json transition \
  --task-id TASK-0001 --state succeeded --evidence "https://github.com/owner/repo/actions/runs/123"
```

## Current boundary

This helper is not yet wired into the intake/dispatch workflow, so it does not
currently coordinate real department jobs. Workflow integration must preserve
the ledger as an artifact, correlate child receipts, handle concurrent writers,
and prove retries are idempotent before the coordinator can claim orchestration.
A JSON artifact has retention limits and is not a substitute for durable shared
storage. No external service, paid API, new secret, or persistent runner is used.
