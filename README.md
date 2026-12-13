# AI Command Center

A free-first coordination hub for the user's projects.

## Connected projects
- `wjw67510/solana-meme-ai-researcher` — early token discovery, risk research, and candidate reporting.
- `wjw67510/wjw67510-rea-lab` — authorized reverse engineering and application analysis.

## What is installed
- A central project registry and structured task contract.
- A task-request issue form.
- A reusable GitHub Actions executor callable from registered projects.\n- An optional free local coding-agent mode using Aider + Ollama + Qwen2.5-Coder 3B; it produces a reviewable patch artifact and does not auto-merge.
- A meme-researcher test entry point.
- An REA entry point for its existing full CI qualification and a bounded JavaScript/Electron analysis path.
- Standard result artifacts with workflow links and explicit completion status.
- A free-first policy and approval gates for paid services, secrets, destructive actions, and unclear authorization.

## How execution works
1. ChatGPT translates the user's desired outcome into a bounded task and acceptance criteria.
2. Changes are made in the relevant project and verified there.
3. Registered repositories can call the reusable executor in this repository.
4. GitHub Actions provides test/analysis evidence and a result artifact.
5. The user receives a short outcome report, not raw logs.

## Current entry points
- Meme researcher: Actions → **AI Command Center - Meme Researcher** → Run workflow. Choose `tests` for unit tests or `ai-agent` for a local-model coding attempt. The agent returns a patch artifact; it does not trigger a live market scan or Telegram message.
- REA lab: Actions → **AI Command Center - REA Lab** → Run workflow. Choose full CI qualification, JavaScript/Electron target analysis, or `ai-agent` for a local-model coding attempt. Analysis requires an authorized target already present inside that repository.
- For ordinary work, the user can state the goal in the ChatGPT conversation; ChatGPT can work on repository files and create PRs through the connected GitHub integration.

## Honest limitations
This is a working coordination and verification layer with an optional best-effort local coding agent, not a powerful or always-on autonomous coding service. The agent downloads Ollama and a small Qwen2.5-Coder 3B model on demand, so quality and speed are limited by the standard runner's CPU/RAM. It produces a patch artifact for review; it does not auto-merge or run continuously. GitHub Actions does not automatically read ChatGPT conversations. The current GitHub connector has no workflow-dispatch action, so ChatGPT cannot start these manual Actions entry points directly through that connector.

No paid model/API, prepaid credits, broad cross-repository token, or private secret is required for the installed workflows. Standard GitHub-hosted runner use remains free for public repositories; large runners are not used. Any future AI runtime integration must be separately evaluated for cost, permissions, and security before activation.

## Completion standard
A task is complete only when supported by concrete evidence: a merged commit/PR, successful workflow run, test report, analysis artifact, or verified delivery result. A successful unit-test run is not proof that a real-world market scan or Telegram delivery occurred.
