# Multi-department plan artifact

## Current behavior

The command intake workflow detects distinct work domains and, when more than one is present, creates a plan artifact using `scripts/build_department_plan.py`.

The builder validates:
- at least two distinct workstreams;
- required domain, department, role, and execution-status fields;
- exactly one matching lead-domain workstream with the lead role;
- non-empty task identity, goal, and lead domain;
- list-shaped capability declarations;
- every workstream remains `planned_not_executed`.

It writes `department-plan/plan.json` and `department-plan/PLAN.md`. The workflow uploads both as a 30-day artifact.

## Important execution boundary

This is decomposition and audit packaging only. It does not fan out work to supporting departments, create independent child tasks, schedule dependencies, retry partial failures, or collect child receipts. A plan artifact is not proof that any department executed.

Cross-repository execution still uses the existing single-target dispatch path and requires the configured least-privilege GitHub App credentials. Do not mark a department adapter operational until a real target run and correlated evidence receipt have been verified.

## Tests

Run all command-center unit tests:

```bash
python -m unittest discover -s tests -v
```

The department plan builder has focused validation and CLI artifact tests in `tests/test_build_department_plan.py`.
