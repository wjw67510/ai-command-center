# Universal Orchestrator Architecture

## Mission
One natural-language request enters one coordinator. The coordinator classifies intent, selects a registered project and domain specialist, creates an execution plan, runs only available adapters, validates outputs, and returns a concise result with evidence and blockers.

## Core pipeline
1. Intake: capture the desired outcome and constraints.
2. Classify: map the request to a domain using `config/capabilities.json`.
3. Plan: split work into ordered tasks with acceptance criteria and dependencies.
4. Route: use registry-defined project keywords and routing domains; explicit project selection takes precedence.
5. Execute: invoke only declared adapters. Missing authorization or runtime support means blocked, not success.
6. Verify: run relevant tests, fact checks, output checks, and safety checks.
7. Approval: pause before external publishing, messages, purchases, trading, production deployment, destructive actions, or permission/secret changes.
8. Deliver: return artifacts, destination, evidence, actual limitations, and any required user action.

## Project onboarding contract
Each project has a unique ID, exact owner/repository, purpose, supported domains, routing domains/keywords, constraints, and status. New projects can be selected by their registry ID or discovered through registry keywords. A project is executable only when its status is `registered` or `active`, and its receiver workflow and authorization are in place.

## Adapter contract
An adapter declares domains, capabilities, permissions, cost class, inputs, outputs, side effects, approval requirements, timeout/retry policy, health check, and evidence format. Missing credentials or runtime support means `blocked`, not success.

## Current implementation truth
- Implemented: GitHub Actions intake, registry-driven routing, single-target GitHub App dispatch and target-run completion polling, owner-only ChatGPT command-branch entry points, bounded Ollama/Aider execution with domain-aware Qwen2.5 general/coder model selection, CI validation, review artifacts, and task reports.
- Installed: routed-task receiver workflows on the default branches of `wjw67510/solana-meme-ai-researcher` and `wjw67510/wjw67510-rea-lab`.
- Target execution differs: Solana uses the pinned central reusable executor; REA Lab uses a local bounded executor to avoid a reusable-workflow startup failure.
- ChatGPT-originated tasks can use the owner-only command-branch route without a custom GitHub App secret. The assistant can create a review PR through the connected GitHub integration after verifying the run output.
- Workflow-driven PR creation with `GITHUB_TOKEN` requires the repository's **Allow GitHub Actions to create and approve pull requests** setting. A workflow permission declaration alone does not override this repository setting.
- Actions-only central-to-target dispatch remains blocked pending the custom GitHub App ID/private key and a harmless end-to-end test.
- Not implemented in the repository runtime: persistent 24/7 workers, browser/phone/device control, actual image/video/audio rendering, social account publishing, and external analytics ingestion.
