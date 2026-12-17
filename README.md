# AI Command Center — GitHub task routing and bounded execution prototype

A free-first **control-plane prototype** for routing GitHub-based tasks to registered projects and running bounded code/document changes on temporary GitHub Actions runners. It is not yet a general-purpose autonomous AI command center.

The current implementation provides deterministic keyword-based classification and project routing, a bounded Ollama + Aider execution path, and a metadata-only open-source radar. It does **not** yet provide semantic natural-language understanding, task-DAG planning, multi-agent collaboration, durable queues, a mobile control panel, browser/device control, media rendering, social publishing, or a verified cross-repository end-to-end workflow. See [Capability Status](CAPABILITY_STATUS.md) for evidence-based status.

## One command center, many departments

The repository keeps one central inbox and logical department labels in configuration; these labels are not independent agents, workers, or services. Add new task areas to the central registry rather than creating a department repository. Only projects with their own code/data should be separate execution targets. See [One Command, Many Departments](docs/ONE_COMMAND_MANY_DEPARTMENTS.md), `config/departments.json`, and [Capability Status](CAPABILITY_STATUS.md).

## Registered projects
- `wjw67510/ai-command-center` — universal task intake and orchestration.
- `wjw67510/solana-meme-ai-researcher` — very-early Solana token discovery and risk research.
- `wjw67510/wjw67510-rea-lab` — authorized web, Android, Electron, and native application analysis.

## Permanent operating rules

The user's standing requirements are recorded in [Commander Charter](docs/COMMANDER_CHARTER.md). Task intake and the daily radar reference this charter so operating rules do not depend on chat history.

## One-command task intake
Open **Actions → AI Command Center - Universal Task Intake → Run workflow**. Describe the desired outcome and leave project/domain on auto-detect. The router currently uses deterministic keyword matching and registered domains; it does not understand intent semantically, resolve negation reliably, or decompose compound requests. You can also enter an exact registered project ID when you want to override automatic routing.

- General work stays in the coordinator.
- Solana/meme-token research routes to the Solana research project.
- Reverse engineering and supported security-analysis tasks route to REA Lab.
- New projects can add routing keywords/domains during self-service registration; no hard-coded project dropdown update is required.

## Current execution
The central repository can run a bounded Ollama + Aider agent on a temporary GitHub-hosted runner. It selects a small Qwen2.5 3B-family model; this is a constrained fallback for small code/document tasks, not a reliable general planner or multi-agent system. A successful agent step alone is not proof that a task was delivered.

Execution is target-specific:
- Solana uses the pinned central reusable executor.
- REA Lab uses its own local command workflow because its cross-repository reusable-workflow route failed before job creation. The local REA workflow independently validates registration and uses the same free local Ollama/Aider approach.
- ChatGPT-originated commands may use an owner-only temporary `command/*` branch. A task is not complete until its final run, required artifact, verification, and (when applicable) review PR are checked. PR creation can fail independently of agent execution; a pushed branch is not a completed delivery.
- Actions-only cross-repository dispatch still requires a least-privilege GitHub App. See [Cross-repository routing](docs/CROSS_REPO_ROUTING.md).

## Genuine limitations
- GitHub Actions runners are temporary jobs, not a 24/7 daemon.
- Automatic PR creation from a workflow's `GITHUB_TOKEN` requires the repository setting **Allow GitHub Actions to create and approve pull requests**. If disabled, an agent may push a branch while PR creation fails. This is a delivery failure or manual-review state, not a completed task; no fallback PR is guaranteed.
- Cross-repository dispatch is not end-to-end verified until a harmless routed test proves target execution, task-correlated artifact return, and final verification. Current run-title polling is a known reliability limitation.
- Browser/phone/device control, actual image/video/audio rendering, platform publishing, and analytics are not connected to the repository runtime yet.
- Free/open-source code does not guarantee free compute, model availability, platform API access, or hosting.

## Safety
Free/open-source first. No paid API or prepaid service without approval. No external publishing, sending messages, spending, trading/wallet signing, production deployment, destructive data changes, secret creation, or permission changes without explicit approval. No auto-merge. Every completion claim must be backed by run evidence, artifacts, or a target PR.

See [Capability Status](CAPABILITY_STATUS.md), [Execution Boundaries](docs/EXECUTION_BOUNDARIES.md), [Project Onboarding](docs/PROJECT_ONBOARDING.md), and [Universal Orchestrator](docs/UNIVERSAL_ORCHESTRATOR.md).
