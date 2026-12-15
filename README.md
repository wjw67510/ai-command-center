# AI Command Center

A free-first, extensible coordinator for projects and work across many domains. The goal is one natural-language request, automatic project routing, bounded execution, and evidence-based delivery.

## One command center, many departments

The system is organized like a central government: one command inbox, specialist departments, shared execution services, and one result center. Departments are logical modules in this repository—not separate repositories. New task areas should be added to the central department/adapter registries rather than creating a new repository. See [One Command, Many Departments](docs/ONE_COMMAND_MANY_DEPARTMENTS.md) and `config/departments.json`.

## Registered projects
- `wjw67510/ai-command-center` — universal task intake and orchestration.
- `wjw67510/solana-meme-ai-researcher` — very-early Solana token discovery and risk research.
- `wjw67510/wjw67510-rea-lab` — authorized web, Android, Electron, and native application analysis.

## One-command task intake
Open **Actions → AI Command Center - Universal Task Intake → Run workflow**. Describe the desired outcome and leave project/domain on auto-detect. The router uses registry-defined keywords and specialist domains. You can also enter an exact registered project ID when you want to override automatic routing.

- General work stays in the coordinator.
- Solana/meme-token research routes to the Solana research project.
- Reverse engineering and supported security-analysis tasks route to REA Lab.
- New projects can add routing keywords/domains during self-service registration; no hard-coded project dropdown update is required.

## Current execution
The central repository uses a bounded local Ollama + Aider agent on a temporary GitHub-hosted runner. It selects Qwen2.5-Coder 3B for software/security tasks and Qwen2.5 3B for general writing/research tasks; this is a small CPU-friendly fallback, not a frontier model.

Execution is target-specific:
- Solana uses the pinned central reusable executor.
- REA Lab uses its own local command workflow because its cross-repository reusable-workflow route failed before job creation. The local REA workflow independently validates registration and uses the same free local Ollama/Aider approach.
- ChatGPT-originated commands use an owner-only temporary `command/*` branch with a `[COMMAND]` commit. The assistant verifies the target run and can create a review PR through the connected GitHub integration.
- Actions-only cross-repository dispatch still requires a least-privilege GitHub App. See [Cross-repository routing](docs/CROSS_REPO_ROUTING.md).

## Genuine limitations
- GitHub Actions runners are temporary jobs, not a 24/7 daemon.
- Automatic PR creation from a workflow's `GITHUB_TOKEN` requires the repository setting **Allow GitHub Actions to create and approve pull requests**. If disabled, an agent may complete and push a deliverable branch while its PR-creation step fails; the assistant can create the review PR through the connected GitHub integration.
- Cross-repository dispatch is not end-to-end verified until the GitHub App settings are configured and a harmless routed test produces a target Actions run and artifact.
- Browser/phone/device control, actual image/video/audio rendering, platform publishing, and analytics are not connected to the repository runtime yet.
- Free/open-source code does not guarantee free compute, model availability, platform API access, or hosting.

## Safety
Free/open-source first. No paid API or prepaid service without approval. No external publishing, sending messages, spending, trading/wallet signing, production deployment, destructive data changes, secret creation, or permission changes without explicit approval. No auto-merge. Every completion claim must be backed by run evidence, artifacts, or a target PR.

See [Execution Boundaries](docs/EXECUTION_BOUNDARIES.md), [Project Onboarding](docs/PROJECT_ONBOARDING.md), and [Universal Orchestrator](docs/UNIVERSAL_ORCHESTRATOR.md).
