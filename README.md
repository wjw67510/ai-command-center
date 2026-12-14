# AI Command Center

A free-first, extensible coordinator for projects and work across many domains. The design goal is one natural-language request, one task plan, and the best available registered project/adapter — with evidence-based delivery.

## Current registered projects
- `wjw67510/ai-command-center` — universal task intake, registry, bounded agent execution, and result reporting.
- `wjw67510/solana-meme-ai-researcher` — very-early Solana token discovery and risk research.
- `wjw67510/wjw67510-rea-lab` — authorized web, Android, Electron, and native application analysis.

## One-command task entry
Open **Actions → AI Command Center - Universal Task Intake → Run workflow**. Enter only the outcome you want. Project selection defaults to natural-language auto-detection using each project's routing hints, with an optional exact project ID override:
- Tasks for this repository run through the local bounded executor.
- Tasks for another registered repository are sent as a `repository_dispatch` event only when the least-privilege GitHub App credentials are configured and the target repository has installed the receiver workflow.
- An accepted dispatch is not a completed task; verify the target workflow run, artifact, and resulting review PR.

Owner-authored `[COMMAND]` issues remain a convenient intake route for work on the command-center repository.

## Add any new project
Open **Actions → AI Command Center - Register Project → Run workflow**. Enter a stable project ID, exact public GitHub repository, purpose, domains, and constraints. It validates the entry and opens a review-required registry PR with `pending_onboarding` status. Install [the receiver workflow template](templates/project-task-template.yml) in the target repository, authorize the central GitHub App for that repository, run a harmless test, and only then mark it `registered`. See [Project Onboarding](docs/PROJECT_ONBOARDING.md).

## Work domains
Software, content, image/design, video/audio, business/office, data/research, web/mobile, security/reverse engineering, finance/crypto research, education, agent automation, and IoT/robotics. Domain names and adapter status live in `config/capabilities.json`.

## What is genuinely connected today
- GitHub Actions task intake and registry validation.
- Self-service project registration PRs.
- Free local Ollama/Aider code and text-artifact execution on a GitHub-hosted runner in the calling repository.
- CI validation, review PR creation, and downloadable workflow artifacts.
- A cross-repository dispatch path and target receiver template are implemented as scaffolding; actual remote dispatch remains blocked until a narrowly scoped GitHub App is installed, its two secrets are configured, and each target repository installs the receiver workflow.

## Not connected yet
- Always-on 24/7 agent hosting; GitHub-hosted runners are event-driven and temporary.
- Browser/phone/device control.
- Image/video/audio generation adapters in the GitHub runtime.
- WeChat, Douyin, Toutiao, Bilibili, Xiaohongshu or other platform account authorization and publishing.
- External analytics ingestion.
- An external MCP server registry/runtime.

These gaps are recorded explicitly in `config/capabilities.json`. Open-source code alone does not supply model compute, platform credentials, or publishing permission.

## Safety and approvals
External publishing, sending messages, spending, trading/wallet signing, production deployment, destructive data changes, new secrets, and permission changes require explicit user approval. Research, drafts, read-only analysis, local tests, and review PRs can run within their declared limits. No auto-merge.

## Design
See [Universal Orchestrator Architecture](docs/UNIVERSAL_ORCHESTRATOR.md), [Project Onboarding](docs/PROJECT_ONBOARDING.md), and [Execution Boundaries](docs/EXECUTION_BOUNDARIES.md).
