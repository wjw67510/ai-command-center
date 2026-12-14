# Execution boundaries

## What this hub can do now
- Keep project identities, goals, constraints, and task records in one place.
- Validate configuration and task records with GitHub Actions.
- Provide a repeatable evidence-based completion report.

## What it cannot honestly claim yet
- It is not a hosted autonomous AI agent.
- It cannot automatically read every new ChatGPT message.
- It cannot invoke a model for free merely because the orchestration code is open source.
- It cannot dispatch into private or other repositories without an authorized credential or GitHub App installation with suitable permissions.\n- GitHub-hosted runners are temporary jobs, not persistent 24/7 services.
- REA analysis is only available for target types and tools actually installed on the selected runner.

The AI editing step runs without persisted checkout credentials. The PR-publishing step receives the repository token only after the edit is complete. Agent-generated patches are rejected if they touch workflow/action definitions or contain common private-key/token signatures.\n\n## Approval gates
Require explicit user approval before:
- enabling paid services, paid models, or prepaid API credits;
- adding secrets, tokens, or broad repository permissions;
- destructive operations, publishing externally, or changing financial/trading behavior;
- accessing targets where authorization is unclear.

## Evidence standard
A completion claim must cite at least one concrete artifact: merged commit/PR, successful workflow run, test report, scan artifact, or verified delivery result. A successful workflow that did not perform the intended real-world scan is not proof that the scan succeeded.
