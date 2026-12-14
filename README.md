# AI Command Center

A free-first, extensible coordinator for projects and work across many domains. The design goal is one natural-language request, one task plan, and the best available registered project/adapter — with evidence-based delivery.

## Current registered projects
- `wjw67510/ai-command-center` — universal task intake, registry, bounded agent execution, and result reporting.
- `wjw67510/solana-meme-ai-researcher` — very-early Solana token discovery and risk research.
- `wjw67510/wjw67510-rea-lab` — authorized web, Android, Electron, and native application analysis.

## Add any new project
Open **Actions → AI Command Center - Register Project → Run workflow**. Enter the public GitHub repository, project purpose, and supported domain IDs. It validates the entry and opens a review-required registry PR with `pending_onboarding` status. Then install the caller workflow in that repository and verify a test run before marking it `registered`. See [Project Onboarding](docs/PROJECT_ONBOARDING.md).

## Work domains
Software, content, image/design, video/audio, business/office, data/research, web/mobile, security/reverse engineering, finance/crypto research, education, agent automation, and IoT/robotics. Domain names and adapter status live in `config/capabilities.json`.

## Current task entry
Open **Actions → AI Command Center - Universal Task Intake → Run workflow** and describe the outcome in natural language. Or create an owner-authored issue using **New issue → AI Command Center task**. The current GitHub runner uses a bounded local Ollama + Qwen2.5-Coder 3B + Aider agent for work in the calling repository, then uploads a report/patch and creates a review-required PR when appropriate.

## What is genuinely connected today
- GitHub Actions task intake and validation.
- Extensible project registry and self-service registration PRs.
- Domain and adapter capability catalog.
- Free local Ollama/Aider code and text-artifact execution on a GitHub-hosted runner.
- CI validation, review PR creation, and downloadable workflow artifacts.

## What is not connected yet
- Automatic cross-repository dispatch from the central workflow. Each repository needs an installed caller workflow and least-privilege authorization.
- Always-on 24/7 agent hosting.
- Browser/phone/device control.
- Image/video/audio generation adapters in the repository runtime.
- WeChat, Douyin, Toutiao, Bilibili, Xiaohongshu or other platform account authorization and publishing.
- External analytics ingestion.

These gaps are recorded explicitly in `config/capabilities.json`. Open-source code alone does not supply model compute, platform credentials, or publishing permission.

## Safety and approvals
External publishing, sending messages, spending, trading/wallet signing, production deployment, destructive data changes, new secrets, and permission changes require explicit user approval. Research, drafts, read-only analysis, local tests, and review PRs can run within their declared limits. No auto-merge.

## Design
See [Universal Orchestrator Architecture](docs/UNIVERSAL_ORCHESTRATOR.md) and [Execution Boundaries](docs/EXECUTION_BOUNDARIES.md).
