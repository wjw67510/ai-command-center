# Execution boundaries

## What this hub can do now
- Keep project identities, goals, constraints, and task records in one place.
- Validate configuration and task records with GitHub Actions.
- Execute bounded code/text tasks in the calling repository with the free local Ollama/Aider runtime.
- Resolve a registered target project and, after explicit GitHub App configuration plus receiver installation, dispatch a bounded task event to that repository.
- Produce review-required PRs and workflow artifacts for verification.

## What it cannot honestly claim yet
- It is not a hosted autonomous AI agent or a 24/7 daemon.
- It cannot automatically read every new ChatGPT message; you must submit a task through the supported intake.
- It cannot invoke a model for free merely because orchestration code is open source; GitHub runner time and model compute are still finite.
- Cross-repository dispatch is not active until the GitHub App is installed on the selected repositories, its App ID/private key secrets are configured, and the target receiver workflow is installed.
- A successful HTTP 204 dispatch response does not prove the target workflow ran or completed.
- It cannot control a phone/device or publish to social platforms without a supported runtime, account authorization, and explicit approval.
- Image/video/audio generation is not connected to the GitHub runtime.
- REA analysis is only available for target types and tools actually installed on the selected runner.

## Approval gates
Require explicit user approval before:
- enabling paid services, paid models, or prepaid API credits;
- adding secrets, tokens, or repository permissions;
- destructive operations, publishing externally, or changing financial/trading behavior;
- accessing targets where authorization is unclear.

## Evidence standard
A completion claim must cite at least one concrete artifact: merged commit/PR, successful workflow run, test report, scan artifact, or verified delivery result. A successful workflow that did not perform the intended real-world scan is not proof that the scan succeeded.
