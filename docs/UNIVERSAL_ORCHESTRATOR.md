# Universal Orchestrator Architecture

## Mission
One natural-language request enters one coordinator. The coordinator classifies intent, selects a registered project and domain specialist, creates an execution plan, runs only available adapters, validates outputs, and returns a concise result with evidence and blockers.

## Core pipeline
1. Intake: capture goal, desired output, deadline/constraints, target project, and risk level.
2. Classify: map the request to one or more domains in `config/capabilities.json`.
3. Plan: split work into ordered tasks with acceptance criteria, dependencies, and required adapters.
4. Route: select a registered project or a standalone capability adapter. Never infer that a repository or account is connected.
5. Execute: use the adapter's declared capabilities only. Each adapter reports started/completed/blocked/failed and evidence.
6. Verify: run relevant tests, fact checks, output checks, and policy/safety checks.
7. Approval: pause before external publishing, messages, purchases, trading, production deployment, destructive actions, or permission/secret changes.
8. Deliver: return the artifact, destination, evidence, actual limitations, and next user action.

## Project onboarding contract
Every project registration must have a unique lowercase ID, exact owner/repository, purpose, supported domains, allowed task modes, constraints, and a workflow caller based on `templates/project-task-template.yml`. A project is not active until the repository exists, registry validation passes, and its caller workflow is installed and verified.

## Adapter contract
An adapter declares: ID, version, domains, capabilities, required permissions, cost class, inputs, outputs, side effects, approval requirements, timeout/retry policy, health check, and evidence format. Missing credentials or runtime support means `blocked`, not success.

## Extensibility
Projects and domains are data-driven. New project records do not require changing the task schema. New adapter implementations must be added behind the adapter contract and covered by validation before being marked implemented.

## Current implementation truth
- Implemented: GitHub Actions intake, registered-project validation, bounded Ollama/Aider coding/text task execution in the calling repository, CI validation, review PRs, and report artifacts.
- Not implemented: dynamic cross-repository dispatch from the central workflow, hosted always-on workers, live browser/device control, image/video generation inside GitHub Actions, social account publishing, and external analytics ingestion.
- These are explicit adapter gaps, not features to claim as complete.
