# Task ledger and execution attempts

The task ledger is a deterministic JSON artifact, not a hosted database. It preserves each task's state history and now records an append-only attempt history.

Each transition to `running` creates a distinct attempt ID (or accepts an explicit one), attempt number, start time, and optional GitHub Actions run ID. A terminal transition records the attempt outcome, finish time, run ID, evidence references, and optional receipt reference. Retrying a failed or blocked task creates a new attempt; it does not overwrite the earlier attempt. Each task has a configurable retry ceiling (default 3, maximum 10); reaching it blocks re-queueing and requires manual intervention.

The ledger rejects duplicate attempt IDs, concurrent active attempts, and a successful terminal state without a recorded running attempt and evidence. Dependencies must still be succeeded before a task can run.

CLI examples:

```sh
python scripts/task_ledger.py --ledger task-ledger.json create \
  --task-id child-123 --goal "Produce verified research" --idempotency-key child-123 --max-attempts 3
python scripts/task_ledger.py --ledger task-ledger.json transition \
  --task-id child-123 --state queued
python scripts/task_ledger.py --ledger task-ledger.json transition \
  --task-id child-123 --state running --run-id 987654 --attempt-id child-123-attempt-1
python scripts/task_ledger.py --ledger task-ledger.json transition \
  --task-id child-123 --state succeeded --run-id 987654 \
  --receipt-ref artifact://receipt --evidence artifact://deliverable
```

A retry remains an explicit orchestration decision. The ledger does not infer that a missing run is safe to retry, does not automatically replay a dispatch, and does not provide durable cross-run storage until a workflow persists the artifact in an approved state store.
