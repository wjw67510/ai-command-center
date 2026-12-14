# Universal Orchestrator Architecture

## Mission
One natural-language request enters one coordinator. The coordinator classifies intent, selects a registered project and domain specialist, creates an execution plan, runs only available adapters, validates outputs, and returns a concise result with evidence and blockers.

## Core pipeline
1. Intake: capture goal, project ID, domain, output format, and constraints.
2. Resolve: look up the project in the central registry; only `active` or `registered` projects are executable.
3. Auto-select: rank registered projects by explicit `routing_keywords`; when no unique keyword winner exists, use a uniquely matching specialist domain; otherwise fall back to the central coordinator. An explicit project ID overrides auto-detection.
4. Route: execute locally when the selected project is the command-center repository; otherwise send a bounded `repository_dispatch` event using a short-lived GitHub App installation token scoped to that one target repository.
4. Receive: the target repository installs `templates/project-task-template.yml`, which invokes the central reusable executor in the target repository's context.
5. Execute: use only the adapter capabilities actually declared. The target repository's own `GITHUB_TOKEN` is used for local changes and review PRs.
6. Verify: inspect target workflow run, artifact/report, PR, tests, and CI. A dispatch HTTP 204 is event acceptance only.
7. Approval: pause before external publishing, messages, purchases, trading, production deployment, destructive actions, or permission/secret changes.
8. Deliver: return the artifact, destination, evidence, actual limitations, and next user action.

## Project onboarding contract
Every project registration has a unique lowercase ID, exact owner/repository, purpose, supported domains, default mode, constraints, and a receiver workflow. A project remains pending until its receiver is installed and its end-to-end task run is verified.

## Adapter contract
An adapter declares: ID, status, domains, capabilities, required permissions, cost class, inputs, outputs, side effects, approval requirements, timeout/retry policy, health check, and evidence format. Missing credentials or runtime support means `blocked`, not success.

## Extensibility
Projects and domains are data-driven. New project records do not require changing the task schema. New adapter implementations must be added behind the adapter contract and covered by validation before being marked implemented.

## Current implementation truth
- Implemented: GitHub Actions intake, project-registry lookup, local bounded Ollama/Aider execution, CI validation, review PRs, and result artifacts.
- Scaffolded: cross-repository event routing, one-repository GitHub App token minting, and the target receiver workflow template.
- Not implemented: installed/configured cross-repository GitHub App credentials, always-on workers, live browser/device control, image/video/audio generation in GitHub Actions, social account publishing, and external analytics ingestion.
