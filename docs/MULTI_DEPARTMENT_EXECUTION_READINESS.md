# Multi-department execution readiness

The task intake currently creates an auditable workstream plan. A plan is not a dispatch and must not be reported as execution.

After plan creation, `scripts/build_execution_manifest.py` validates every workstream against the department registry and domain capability catalog. It emits machine-readable JSON and a human-readable report.

## Readiness states

- `blocked`: the department/domain/capability declaration is invalid or incomplete.
- `adapter_mapping_required`: the declaration is valid, but the registry does not yet prove an exact capability-to-adapter binding.
- `ready`: reserved for a future state in which an exact adapter binding is explicitly registered and verified.

The current manifest intentionally does not mark any workstream ready merely because a broad adapter exists. Execution remains `not_started` until a separate executor produces correlated run evidence and a verified receipt.

## Local validation

```bash
python -m unittest tests.test_build_execution_manifest -v
python scripts/build_execution_manifest.py --plan department-plan/plan.json --departments config/departments.json --capabilities config/capabilities.json
```
