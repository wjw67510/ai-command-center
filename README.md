# AI Command Center

A free-first, extensible coordinator for projects and work across many domains. The goal is one natural-language request, automatic project routing, bounded execution, and evidence-based delivery.

## Registered projects
- `wjw67510/ai-command-center` — universal task intake and orchestration.
- `wjw67510/solana-meme-ai-researcher` — very-early Solana token discovery and risk research.
- `wjw67510/wjw67510-rea-lab` — authorized web, Android, Electron, and native application analysis.

## One-command task intake
Open **Actions → AI Command Center - Universal Task Intake → Run workflow**. Describe the desired outcome, optionally select a project, or leave project routing automatic. The router uses the live project registry and task wording. You can also create an owner-authored `[COMMAND]` issue.

- General work stays in the coordinator.
- Solana/meme-token research routes to the Solana research project.
- Reverse engineering and supported security-analysis tasks route to REA Lab.
- Explicit project selection takes precedence.

## Current execution
The central repository uses a bounded local Ollama + Qwen2.5-Coder 3B + Aider agent on a temporary GitHub-hosted runner. The executor works in the calling repository, uploads artifacts, and creates review-required PRs when there are changes. It does not auto-merge.

Cross-repository routing is implemented with a short-lived GitHub App installation token scoped to the selected target. The Solana and REA repositories still need the routed-task receiver event added to their existing caller workflows, and the one-time App settings must be configured before end-to-end dispatch is available. See [Cross-repository routing](docs/CROSS_REPO_ROUTING.md). Dispatch acceptance is not completion evidence.

## Genuine limitations
- A one-time GitHub App installation and two repository settings are required for cross-repository dispatch; code cannot create its own authorization.
- Target caller workflows must be installed in the target repositories.
- GitHub-hosted runners are temporary jobs, not a 24/7 daemon.
- Browser/phone/device control, actual image/video/audio rendering, platform publishing, and analytics are not connected to the repository runtime yet.
- Free/open-source code does not guarantee free compute, model availability, platform API access, or hosting.

## Safety
Free/open-source first. No paid API or prepaid service without approval. No external publishing, sending messages, spending, trading/wallet signing, production deployment, destructive data changes, secret creation, or permission changes without explicit approval. No auto-merge. Every completion claim must be backed by run evidence, artifacts, or a target PR.

See [Execution Boundaries](docs/EXECUTION_BOUNDARIES.md), [Project Onboarding](docs/PROJECT_ONBOARDING.md), and [Universal Orchestrator](docs/UNIVERSAL_ORCHESTRATOR.md).
