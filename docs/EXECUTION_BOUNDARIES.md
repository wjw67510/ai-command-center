# Execution boundaries

## What this hub can do now
- Keep project identities, goals, constraints, and task records in one place.
- Route tasks from a live project registry using project keywords and routing domains.
- Dispatch to a selected repository through a short-lived, single-target GitHub App installation token when configured, or let ChatGPT create a scoped owner-authored `[COMMAND]` issue directly in the selected target.
- Receive routed tasks in the Solana research and REA Lab repositories; each runs in its own repository context.
- Run bounded local Ollama/Aider tasks on temporary GitHub-hosted runners, selecting a small general or coding model by domain/task wording.
- Validate configuration, create review-required PRs, and upload result artifacts.

## What it cannot honestly claim yet
- It is not a hosted autonomous AI agent and cannot automatically read every new ChatGPT message.
- The included small local models are free/open-weight, but CPU runtime, quality, and context limits apply; open-source orchestration code does not make hosting or compute unlimited.
- The GitHub Actions-only dispatch path is not end-to-end verified until the custom App is installed on selected targets with Contents write and Actions read, its coordinator ID/private key settings are configured, and a harmless routed task produces target-run evidence. The ChatGPT issue path uses the existing connected GitHub account instead.
- A successful dispatch request proves only event acceptance, not that the target task ran or completed.
- GitHub-hosted runners are temporary jobs, not persistent 24/7 services.
- Actual image/video/audio rendering, social publishing, browser/device control, and external analytics are not connected to the repository runtime.
- REA analysis is limited to target types and tools actually installed on the selected runner.

The AI editing step runs without persisted checkout credentials. The PR-publishing step receives the repository token only after the edit is complete. Agent-generated patches are rejected if they touch workflow/action definitions or contain common private-key/token signatures.

## Approval gates
Require explicit user approval before:
- enabling paid services, paid models, or prepaid API credits;
- adding secrets, tokens, or broad repository permissions;
- destructive operations, publishing externally, or changing financial/trading behavior;
- accessing targets where authorization is unclear.

## Evidence standard
A completion claim must cite at least one concrete artifact: merged commit/PR, successful workflow run, test report, scan artifact, or verified delivery result. A successful workflow that did not perform the intended real-world work is not proof that the intended real-world work succeeded.
